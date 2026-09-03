import os
import tempfile
import time
import uuid
import asyncio
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from beanie import PydanticObjectId
from google.genai.errors import ServerError
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.auth.dependencies import get_current_user
from app.db.wardrobe_item import get_pending_items, get_items, save_wardrobe_item
from app.exceptions import UnsupportedCategoryError, UnusableImageError

from app.models.image_upload_job import ImageUploadJob
from app.models.user import User
from app.models.wardrobe_schema import WardrobeItem, get_item_class
from app.services.redis_client import redis_client
from app.services.cloudinary_client import get_cloudinary_folder_path, upload_image_to_cloudinary, upload_to_cloudinary
from app.services.fashion_clip import generate_embedding
from app.services.mongo_client import _mongo_safe
from app.pipelines.upload_pipeline import analyze_clothing_image, build_wardrobe_document, process_wardrobe_image

UPLOAD_DIR = Path("tmp/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter()

async def process_and_store_item(
    image_path: str, owner_id: str, upload_id: str, output_path: str
) -> dict:
    """
    process_wardrobe_image must complete first — get_data and
    generate_embedding both consume the cutout it produces. Once the cutout
    exists, those two are independent (one's a Gemini network call, the
    other's local model inference), so they run concurrently.

    Category is no longer passed in — Gemini detects it inside
    process_wardrobe_image and it comes back on routing_result["category"].
    """
    t0 = time.time()
    routing_result = await process_wardrobe_image(
        image_path=image_path,
        owner_id=owner_id,
        upload_id=upload_id,
        output_path=output_path,
    )
    category = routing_result.category
    folder: str = get_cloudinary_folder_path(owner_id=owner_id, upload_id=upload_id)
    
    cutout_path = routing_result.cutout_path
    
    t1 = time.time()

    schema = get_item_class(category)

    analysis, embedding, segmented_url  = await asyncio.gather(
        analyze_clothing_image(output_path, category=category),
        asyncio.to_thread(generate_embedding, output_path),
        asyncio.to_thread(upload_to_cloudinary, cutout_path, folder=folder)
    )
    routing_result.image.segmented_url = segmented_url

    print(f"analyze, embeddings, cutout and mask upload: {time.time() - t1:.2f}s")

    document = build_wardrobe_document(
        owner_id=owner_id,
        image_result=routing_result.image,
        analysis=analysis,
        embedding=embedding,
    )
    await save_wardrobe_item(document)
    print(f"image upload: {time.time() - t0:.2f}s")
    return document

MAX_IMAGES = 10
MAX_IMAGE_SIZE = 10 * 1024 * 1024       # 10 MB
MAX_TOTAL_SIZE = 50 * 1024 * 1024       # 50 MB
CHUNK_SIZE = 1024 * 1024                 # 1 MB

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}



@router.post("/item/upload")
async def upload_many(
    images: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
):
    # --------------------------------------------------
    # 1. Validate number of images
    # --------------------------------------------------

    if len(images) > MAX_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Maximum {MAX_IMAGES} images are allowed.",
        )

    total_size = 0
    prepared_images: list[dict] = []

    # --------------------------------------------------
    # 2. Validate and create temporary files
    # --------------------------------------------------

    try:
        for image in images:

            # ------------------------------------------
            # MIME type validation
            # ------------------------------------------

            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"{image.filename}: unsupported image type."
                    ),
                )

            # ------------------------------------------
            # Create temporary file
            # ------------------------------------------

            suffix = os.path.splitext(image.filename or "")[1]

            temp_file = tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix,
            )

            temp_path = temp_file.name

            image_size = 0

            try:
                # --------------------------------------
                # Read UploadFile in chunks
                # --------------------------------------

                while chunk := await image.read(CHUNK_SIZE):

                    image_size += len(chunk)
                    total_size += len(chunk)

                    # Per-image limit
                    if image_size > MAX_IMAGE_SIZE:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=(
                                f"{image.filename} exceeds the maximum "
                                f"size of "
                                f"{MAX_IMAGE_SIZE // (1024 * 1024)} MB."
                            ),
                        )

                    # Total request limit
                    if total_size > MAX_TOTAL_SIZE:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=(
                                "Total upload size exceeds the maximum "
                                f"of {MAX_TOTAL_SIZE // (1024 * 1024)} MB."
                            ),
                        )

                    temp_file.write(chunk)

                temp_file.close()

                # --------------------------------------
                # Verify actual image contents
                # --------------------------------------

                try:
                    with Image.open(temp_path) as img:
                        img.verify()

                except (UnidentifiedImageError, OSError):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"{image.filename}: invalid image file."
                        ),
                    )

                prepared_images.append(
                    {
                        "filename": image.filename,
                        "temp_path": temp_path,
                        "size": image_size,
                    }
                )

            except Exception:
                temp_file.close()

                if os.path.exists(temp_path):
                    os.remove(temp_path)

                raise

    except Exception:
        # Clean up all temporary files if validation fails
        for prepared in prepared_images:
            if os.path.exists(prepared["temp_path"]):
                os.remove(prepared["temp_path"])

        raise

    # --------------------------------------------------
    # 3. Upload all images to Cloudinary in parallel
    # --------------------------------------------------

    try:
        cloudinary_urls = []

        for prepared in prepared_images:
            url = await upload_image_to_cloudinary(
                temp_path=prepared["temp_path"],
                folder=f"wardly/{user.id}",
            )

            cloudinary_urls.append(url)
    finally:
        # Temporary files are no longer needed after upload
        for prepared in prepared_images:
            if os.path.exists(prepared["temp_path"]):
                os.remove(prepared["temp_path"])

    # --------------------------------------------------
    # 4. Check Cloudinary upload results
    # --------------------------------------------------

    jobs = []

    for prepared, result in zip(
        prepared_images,
        cloudinary_urls,
    ):

        if isinstance(result, BaseException):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    f"Failed to upload "
                    f"{prepared['filename']}."
                ),
            )

        # ----------------------------------------------
        # Cloudinary returns secure_url
        # ----------------------------------------------

        image_url = result

        # ----------------------------------------------
        # Create job document
        # ----------------------------------------------

        job = ImageUploadJob(
            id=PydanticObjectId(),
            owner_id=str(user.id),
            image_url=image_url,
        )

        jobs.append(job)

    # --------------------------------------------------
    # 5. Insert all jobs into MongoDB
    # --------------------------------------------------

    if jobs:
        print("BEFORE:", [job.id for job in jobs])

        await ImageUploadJob.insert_many(jobs)

        print("AFTER:", [job.id for job in jobs])

        await redis_client.rpush(
            "image_upload_jobs",
            *[str(job.id) for job in jobs]
        )

    # --------------------------------------------------
    # 6. Return job information
    # --------------------------------------------------
    
    return {
        "message": "Images uploaded successfully.",
        "count": len(jobs),
        "total_size": total_size,
        "jobs": [
            {
                "id": str(job.id),
                "image_url": job.image_url, 
                "status": job.status,
                "attempts": job.attempts_left,
                "error": job.error,
            }
            for job in jobs
        ],
    }


@router.post("/item")
async def upload_item(
    file: UploadFile = File(...),
    owner_id: str = Form("user_123"),  # replace with real auth once you have it
):
    upload_id = uuid.uuid4().hex[:8]
    upload_path = UPLOAD_DIR / f"{upload_id}_{file.filename}"
    output_path = str(OUTPUT_DIR / f"{upload_id}.png")

    with open(upload_path, "wb") as f:
        f.write(await file.read())

    try:
        print("Got Request")
        document = await process_and_store_item(
            image_path=str(upload_path),
            owner_id=owner_id,
            upload_id=upload_id,
            output_path=output_path,
        )
    except UnusableImageError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except UnsupportedCategoryError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ServerError:
        raise HTTPException(
            status_code=503,
            detail="Image analysis service is temporarily unavailable. Please try again in a moment.",
        )

    return _mongo_safe(document)


@router.get("/item/all")
async def get_wardrobe_items(user: User = Depends(get_current_user)):
    items = await get_items(str(user.id))
    return {
        "message": "wardrobe items fetched",
        "data": items
    }

@router.get("/item/pending")
async def get_pending_wardrobe_items(user: User = Depends(get_current_user)):
    items = await get_pending_items(str(user.id))
    return {
        "message": "wardrobe pending items fetched",
        "data": items
    }
    
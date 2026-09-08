

from typing import TypeVar

from app.db.wardrobe_item import save_wardrobe_item
from app.models.wardrobe_item.image_info import ImageInfo
from app.models.wardrobe_item_analysis import get_combined_schema
from app.prompts.classify_image_type_prompt import CLASSIFY_IMAGE_TYPE
from app.prompts.wardrobe_item_analysis_prompts import get_combined_prompt


import asyncio
from datetime import datetime
import io
from pathlib import Path
from PIL import Image
from pydantic import BaseModel, TypeAdapter
import time

from app.models.classification import ClassificationResult
from app.models.classification import ClassificationResult, GarmentCategory, ImageType
from app.models.wardrobe_schema import Category,  WardrobeItem,  WardrobeItemDocument

from app.services.groq_client import analyze_image, classify_image
from app.services.key_manager import init_on_startup
from app.services.mongo_client import init_db
from app.services.rembg_service import extract_with_rembg
from app.services.segformer import extract_with_cloth_parser
from app.services.cloudinary_client import build_thumbnail_url, upload_to_cloudinary, get_cloudinary_folder_path, _cloudinary_configured
from app.services.fashion_clip import generate_embedding

from app.exceptions import  UnusableImageError
from app.util.execution_time import execution_time

@execution_time
async def classify_image_type(image_path: str) -> ClassificationResult:
    """
    Ask Gemini whether the image is a garment-only product shot, a mannequin
    shot, a photo of a person wearing the garment, or unusable.
    """

    image = Image.open(image_path)
    image.thumbnail((500,500))

    buffer = io.BytesIO()
    image.save(buffer, format="PNG", quality=75, optimize=True)


    image_bytes = buffer.getvalue()
    
    data = await classify_image(prompt=CLASSIFY_IMAGE_TYPE, image_bytes=image_bytes)

    return data

class Process_Wardrobe_Image_Result(BaseModel):
    category: Category
    reason: str
    cutout_path: str
    image: ImageInfo

@execution_time
async def process_wardrobe_image(
    image_path: str,
    owner_id: str,
    upload_id: str,
    output_path: str | None = None,
) -> Process_Wardrobe_Image_Result:
    """
    Full routing + upload pipeline for a single uploaded wardrobe item photo.
 
    Category is no longer a caller-supplied parameter — Gemini detects it
    in the same classification call as image_type, so the frontend doesn't
    need a category dropdown anymore.
 
    Args:
        upload_id: a correlation ID used only to namespace local temp files
            and Cloudinary folders for THIS upload. It's not the item's
            database identity — that's MongoDB's own _id, assigned when the
            resulting document is inserted.
        output_path: where to save the local cutout PNG. If not given,
            defaults to tmp/{owner_id}/{upload_id}/cutout.png. This path is
            also returned as "cutout_path" so it can be fed straight into
            a follow-up Gemini call for fashion_metadata extraction.
 
    Returns a dict matching the vision_metadata.image / .segmentation shape,
    plus the detected category:
        {
          "image_type": "...",
          "category": "...",
          "reason": "...",
          "cutout_path": "...",   # local path, NOT the same as segmented_url
          "image": {
            "original_url": "...",
            "thumbnail_url": "...",
            "segmented_url": "..."
          },
        }
    Raises:
        UnusableImageError, UnsupportedCategoryError
    """
    folder: str = get_cloudinary_folder_path(owner_id=owner_id, upload_id=upload_id)
    workdir = Path(f"tmp/cutout/{owner_id}/{upload_id}")
    cutout_path = output_path if output_path is not None else str(workdir / "cutout.png")
    mask_path = str(workdir / "mask.png")
    
    classification, original_url = await asyncio.gather(
        classify_image_type(image_path),
        asyncio.to_thread(upload_to_cloudinary, image_path,folder=folder)
    )
 
    if classification.image_type == ImageType.UNUSABLE:
        raise UnusableImageError(classification.reason)
    
 
    if classification.image_type == ImageType.ON_MODEL:
        if classification.category == GarmentCategory.OTHER:
            raise UnusableImageError(
                "This item isn't supported for on-model photos yet. "
                "Please upload a photo of just the item, without a person wearing it."
            )
        cutout_path, mask_path = extract_with_cloth_parser(
            image_path, classification.category.value, cutout_path, mask_path
        )
    else:  # product_flat or product_mannequin — rembg doesn't need a category
        cutout_path, mask_path = extract_with_rembg(
            image_path, cutout_path, mask_path
        )
 
    t0 = time.time()
    thumbnail_url = build_thumbnail_url(original_url)
    print(f"cloundnary time: {time.time() - t0:.2f}s")
    result = Process_Wardrobe_Image_Result(
        category=classification.wear_category,
        reason=classification.reason,
        cutout_path=cutout_path,
        image=ImageInfo(
            original_url= original_url,
            thumbnail_url = thumbnail_url,
            segmented_url = cutout_path,
        )
    )
    # {
    #     "category": classification.wear_category.value,
    #     "reason": classification.reason,
    #     "cutout_path": cutout_path,
    #     "image": {
    #         "original_url": original_url,
    #         "thumbnail_url": thumbnail_url,
    #         "segmented_url": cutout_path,
    #     },
    # }
    return result



T = TypeVar("T", bound=BaseModel)
wardrobe_item_adapter = TypeAdapter(WardrobeItem)

@execution_time
async def analyze_clothing_image(path: str, category: Category) -> WardrobeItem:
    with open(path, 'rb') as f:
        image_bytes = f.read()

    t0 = time.time()

    prompt = get_combined_prompt(category=category)
    schema = get_combined_schema(category=category)

    result = await analyze_image(prompt=prompt, image_bytes=image_bytes, schema=schema)

    combined = {
        **result.model_dump(),
        "category": category,

        # Placeholder values
        "image": {
            "original_url": "",
            "thumbnail_url": "",
            "segmented_url": "",
        },
        "embedding": [],
    }

    data = wardrobe_item_adapter.validate_python(combined)

    print(f"analyze: {time.time() - t0:.2f}s")
    return data


OUTPUT_DIR = Path("tmp/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

@execution_time
async def process_and_store_item(
    image_path: str, owner_id: str, upload_id: str
) -> dict:
    """
    process_wardrobe_image must complete first — get_data and
    generate_embedding both consume the cutout it produces. Once the cutout
    exists, those two are independent (one's a Gemini network call, the
    other's local model inference), so they run concurrently.

    Category is no longer passed in — Model detects it inside
    process_wardrobe_image and it comes back on routing_result["category"].
    """
    output_path = str(OUTPUT_DIR / f"{upload_id}.png")

    routing_result = await process_wardrobe_image(
        image_path=image_path,
        owner_id=owner_id,
        upload_id=upload_id,
        output_path=output_path,
    )
    category = routing_result.category
    folder: str = get_cloudinary_folder_path(owner_id=owner_id, upload_id=upload_id)
    
    cutout_path = routing_result.cutout_path

    analysis, embedding, segmented_url  = await asyncio.gather(
        analyze_clothing_image(output_path, category=category),
        asyncio.to_thread(generate_embedding, output_path),
        asyncio.to_thread(upload_to_cloudinary, cutout_path, folder=folder)
    )
    routing_result.image.segmented_url = segmented_url
    analysis.embedding = embedding
    analysis.image = routing_result.image
    wardrobe_document = WardrobeItemDocument(
        **analysis.model_dump(),
        owner_id=owner_id,
    ) 
    
    await save_wardrobe_item(wardrobe_document)
    return wardrobe_document.model_dump()  # for API response, not the DB document itself


async def test_code():
    print("Server starting...")
    await init_db()
    _cloudinary_configured()
    await init_on_startup()
    output_path = "tmp/output/shirt.png"
    owner_id = "user_123"
 
    print("Script Running ")

    image_result = await process_and_store_item(
            image_path="/home/yashwant/Desktop/Wardrobe/tshirts/tshirt-7.jpg",
            owner_id=owner_id,
            upload_id=str(datetime.now())
        )

    print(image_result)


if __name__ == "__main__":
    asyncio.run(test_code())
import os
import tempfile
import uuid
from pathlib import Path
from PIL import Image, UnidentifiedImageError
from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.auth.dependencies import get_current_user
from app.config.cloudinary_client import upload_image_to_cloudinary
from app.config.redis_client import redis_client
from app.constants.redis_keys import PREPROCESSING_QUEUE_KEY
from app.db.wardrobe_item import get_items, get_pending_items
from app.models.image_upload_job import ImageUploadJob, JobStage, JobStatus
from app.models.user import User

UPLOAD_DIR = Path("tmp/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter()

MAX_IMAGES = 10
MAX_IMAGE_SIZE = 10 * 1024 * 1024       # 10 MB
MAX_TOTAL_SIZE = 50 * 1024 * 1024       # 50 MB
CHUNK_SIZE = 1024 * 1024                 # 1 MB

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}


class UserInputAnswer(BaseModel):
    question: str
    answer: str | list[str]


class UserInputRequest(BaseModel):
    job_id: str
    answers: dict[str, UserInputAnswer]


@router.post("/item/upload")
async def upload_many(
    images: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
):
    if len(images) > MAX_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Maximum {MAX_IMAGES} images are allowed.",
        )

    total_size = 0
    prepared_images: list[dict] = []

    try:
        for image in images:
            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{image.filename}: unsupported image type.",
                )

            suffix = os.path.splitext(image.filename or "")[1]
            temp_file = tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix,
            )
            temp_path = temp_file.name
            image_size = 0

            try:
                while chunk := await image.read(CHUNK_SIZE):
                    image_size += len(chunk)
                    total_size += len(chunk)

                    if image_size > MAX_IMAGE_SIZE:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"{image.filename} exceeds the maximum size of {MAX_IMAGE_SIZE // (1024 * 1024)} MB.",
                        )

                    if total_size > MAX_TOTAL_SIZE:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"Total upload size exceeds maximum of {MAX_TOTAL_SIZE // (1024 * 1024)} MB.",
                        )

                    temp_file.write(chunk)

                temp_file.close()

                try:
                    with Image.open(temp_path) as img:
                        img.verify()
                except (UnidentifiedImageError, OSError):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"{image.filename}: invalid image file.",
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
        for prepared in prepared_images:
            if os.path.exists(prepared["temp_path"]):
                os.remove(prepared["temp_path"])
        raise

    try:
        cloudinary_urls = []
        for prepared in prepared_images:
            url = await upload_image_to_cloudinary(
                temp_path=prepared["temp_path"],
                folder=f"wardly/{user.id}",
            )
            cloudinary_urls.append(url)
    finally:
        for prepared in prepared_images:
            if os.path.exists(prepared["temp_path"]):
                os.remove(prepared["temp_path"])

    jobs = []
    for prepared, result in zip(prepared_images, cloudinary_urls):
        if isinstance(result, BaseException):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload {prepared['filename']}.",
            )

        image_url = result
        job = ImageUploadJob(
            id=PydanticObjectId(),
            owner_id=str(user.id),
            image_url=image_url,
            original_image_url=image_url,
            stage=JobStage.PREPROCESSING,
            status=JobStatus.QUEUED,
        )
        jobs.append(job)

    if jobs:
        await ImageUploadJob.insert_many(jobs)
        await redis_client.rpush(
            PREPROCESSING_QUEUE_KEY,
            *[str(job.id) for job in jobs]
        )

    return {
        "message": "Images uploaded successfully.",
        "count": len(jobs),
        "total_size": total_size,
        "jobs": [
            {
                "id": str(job.id),
                "image_url": job.image_url,
                "stage": job.stage,
                "status": job.status,
                "attempts": job.attempts_left,
                "error": job.error,
            }
            for job in jobs
        ],
    }


@router.post("/item/user-input")
async def submit_user_input(
    data: UserInputRequest,
    user: User = Depends(get_current_user),
):
    """
    Endpoint for frontend to submit user answers to pending questions for an upload job.
    Re-queues the job into Redis to run the pipeline again with the new answers.
    """
    try:
        job = await ImageUploadJob.get(PydanticObjectId(data.job_id))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid job_id format.",
        )

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found.",
        )

    if job.owner_id != str(user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this job.",
        )

    if job.status != JobStatus.WAITING_FOR_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Job is in '{job.status}' status, expected '{JobStatus.WAITING_FOR_USER}'.",
        )

    print(data)
    if job.stage == JobStage.PREPROCESSING:
        for i in range(len(job.preprocessing_questions)):
            job.preprocessing_questions[i].answer = data.answers[job.preprocessing_questions[i].id].answer
    else:
        for i in range(len(job.analysis_questions)):
            job.analysis_questions[i].answer = data.answers[job.analysis_questions[i].id].answer

    job.status = JobStatus.QUEUED
    await job.save()

    await redis_client.rpush(PREPROCESSING_QUEUE_KEY, str(job.id))

    return {
        "message": "User input recorded and job re-queued for processing.",
        "job_id": str(job.id),
        "stage": job.stage,
        "status": job.status,
    }


@router.get("/item/all")
async def get_wardrobe_items(user: User = Depends(get_current_user)):
    items = await get_items(str(user.id))
    return {
        "message": "wardrobe items fetched",
        "data": items,
    }


@router.get("/item/pending")
async def get_pending_wardrobe_items(user: User = Depends(get_current_user)):
    items = await get_pending_items(str(user.id))
    return {
        "message": "wardrobe pending items fetched",
        "data": items,
    }
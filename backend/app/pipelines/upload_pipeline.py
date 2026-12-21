import asyncio
from datetime import datetime, timezone
import io
from pathlib import Path
import time
import traceback
from typing import TypeVar, cast
import uuid

from PIL import Image
from pydantic import BaseModel, TypeAdapter

from app.config.redis_client import redis_client
from app.config.cloudinary_client import build_thumbnail_url, get_cloudinary_folder_path, upload_image_to_cloudinary
from app.constants.redis_keys import PREPROCESSING_QUEUE_KEY
from app.db.wardrobe_item import save_wardrobe_item
from app.enums import category
from app.models.image_upload_job import ImageUploadJob, JobStage, JobStatus
from app.models.llm.base import LLMStatus, Question, QuestionType
from app.models.llm.preprocessing import BoundingBox, PreprocessingResult
from app.models.llm.wardrobe_item_analysis import WardrobeItemAnalysisResult, get_combined_schema
from app.models.wardrobe_schema import Category, WardrobeItem, WardrobeItemDocument
from app.prompts.preprocessing_image_prompt import PREPROCESSING_PROMPT
from app.prompts.wardrobe_item_analysis_prompts import get_combined_prompt
from app.services.fashion_clip import generate_embedding as generate_image_embedding
from app.services.qwen_embeddings import generate_embedding as generate_text_embedding
from app.services.groq_client import analyze_image
from app.services.openrouter_client import preprocessing_image
from app.util.execution_time import execution_time
from app.util.image_storage import TMP_IMAGE_DIR, download_image, remove_image

CONFIDENCE_THRESHOLD = 0.75
T = TypeVar("T", bound=BaseModel)
wardrobe_item_adapter = TypeAdapter(WardrobeItem)


async def crop_and_store_image(
    image_path: Path,
    bbox: BoundingBox,
    owner_id: str,
    job_id: str,
    padding: float = 0.04,
) -> str:
    """Crop the bounding box with padding from the original image and store it."""
    temp_crop_path = None
    try:
        with Image.open(image_path) as img:
            img_w, img_h = img.size

            x_min = max(0.0, bbox.x_min - padding)
            y_min = max(0.0, bbox.y_min - padding)
            x_max = min(1.0, bbox.x_max + padding)
            y_max = min(1.0, bbox.y_max + padding)

            left = int(x_min * img_w)
            top = int(y_min * img_h)
            right = int(x_max * img_w)
            bottom = int(y_max * img_h)

            if right <= left or bottom <= top:
                left, top, right, bottom = 0, 0, img_w, img_h

            cropped_img = img.crop((left, top, right, bottom))
            TMP_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
            temp_crop_path = TMP_IMAGE_DIR / f"crop_{uuid.uuid4().hex}.jpg"
            cropped_img.convert("RGB").save(temp_crop_path, format="JPEG", quality=90)

        folder = get_cloudinary_folder_path(owner_id, job_id)
        cropped_url = await upload_image_to_cloudinary(str(temp_crop_path), folder=folder)
        return cropped_url
    except Exception as e:
        print(f"[upload_pipeline] Cloudinary upload for cropped image failed/skipped: {e}")
        return str(image_path)
    finally:
        if temp_crop_path and temp_crop_path.exists():
            remove_image(temp_crop_path)


async def retry_or_fail(
    job: ImageUploadJob,
    queue_key: str,
    error: str,
) -> ImageUploadJob:
    """
    Retry the job if attempts remain, otherwise mark it as failed.
    """

    job.error.append(error)

    if job.stage == JobStage.PREPROCESSING:
        attempts_left = job.preprocessing_attempts_left
    else:
        attempts_left = job.analysis_attempts_left

    if attempts_left > 0:
        job.status = JobStatus.QUEUED
        await job.save()

        await redis_client.rpush(
            queue_key,
            str(job.id),
        )
    else:
        job.status = JobStatus.FAILED
        await job.save()

    return job

@execution_time
async def preprocessing_pipeline(job: ImageUploadJob) -> ImageUploadJob:
    """
    Stage 1: Preprocessing using Qwen.
    Routes image, evaluates garment presence, categories, bounding box, and handles confidence checks.
    """

    if job.preprocessing_attempts_left <= 0:
        job.status = JobStatus.FAILED
        job.error.append("Exceeded maximum preprocessing attempts (unresolvable_ambiguity).")
        await job.save()
        return job

    job.preprocessing_attempts_left -= 1
    source_url = job.original_image_url or job.image_url
    image_path = None
    try:
        image_path = await download_image(source_url)
        with Image.open(image_path) as img:
            img_copy = img.copy()
            img_copy.thumbnail((500, 500))
            buffer = io.BytesIO()
            img_copy.save(buffer, format="PNG", quality=75, optimize=True)
            image_bytes = buffer.getvalue()

        prompt = PREPROCESSING_PROMPT
        answered_questions = [
            question
            for question in job.preprocessing_questions
            if question.answer is not None
        ]

        if answered_questions:
            answers_summary = "\n".join(
                f"- Question: {question.question} | User Answer: {question.answer}"
                for question in answered_questions
            )

            prompt += (
                "\n\nPRIOR ACCUMULATED USER ANSWERS FOR THIS ITEM:\n"
                f"{answers_summary}\n"
                "Use these user answers to resolve ambiguity and confirm "
                "garment category/type/bbox."
            )

        preprocessing_result = await preprocessing_image(prompt=prompt, image_bytes=image_bytes)
        print(preprocessing_result)
        if preprocessing_result.status == LLMStatus.PROCEED:
            res = preprocessing_result.result
            if res and res.wear_category_confidence >= CONFIDENCE_THRESHOLD and res.sub_type_confidence >= CONFIDENCE_THRESHOLD:
                cropped_url = await crop_and_store_image(
                    image_path=image_path,
                    bbox=res.bounding_box,
                    owner_id=job.owner_id,
                    job_id=str(job.id),
                )
                job.cropped_image_url = cropped_url
                job.preprocessing_result = res
                job.preprocessing_questions = []
                job.stage = JobStage.ANALYSING
                job.status = JobStatus.QUEUED
                await job.save()
            else:
                job.preprocessing_questions = preprocessing_result.questions
                if not job.preprocessing_questions and res:
                    job.preprocessing_questions = [
                        Question(
                            id="garment_type",
                            question=f"Is this item a {res.sub_type} or another type of {res.wear_category.value if hasattr(res.wear_category, 'value') else res.wear_category}?",
                            type=QuestionType.SINGLE_CHOICE,
                            options=[res.sub_type, "Other"],
                            reason="low_confidence",
                        )
                    ]
                job.status = JobStatus.WAITING_FOR_USER
                await job.save()

        elif preprocessing_result.status == LLMStatus.NEEDS_USER_INPUT:
            job.preprocessing_questions = preprocessing_result.questions
            job.status = JobStatus.WAITING_FOR_USER
            await job.save()

        else:
            return await retry_or_fail(
                job=job,
                queue_key=PREPROCESSING_QUEUE_KEY,
                error=(
                    preprocessing_result.reason
                    or "Preprocessing rejected image."
                ),
            )

        return job
    except Exception as err:
        traceback.print_exc()
        return await retry_or_fail(
            job=job,
            queue_key=PREPROCESSING_QUEUE_KEY,
            error=f"Preprocessing exception: {err}",
        )
    finally:
        if image_path != None:
            remove_image(image_path)

@execution_time
async def analysis_pipeline(job: ImageUploadJob) -> ImageUploadJob:
    """
    Stage 1: Preprocessing using Qwen.
    Routes image, evaluates garment presence, categories, bounding box, and handles confidence checks.
    """

    if job.analysis_attempts_left <= 0:
        job.status = JobStatus.FAILED
        job.error.append("Exceeded maximum preprocessing attempts (unresolvable_ambiguity).")
        await job.save()
        return job

    job.analysis_attempts_left -= 1
    source_url = job.cropped_image_url or job.image_url

    if job.preprocessing_result == None:
        job.status = JobStatus.FAILED
        job.error.append("preprocessing might be done but result is not there")
        await job.save()
        return job

    try:
        image_path = await download_image(source_url)
        with Image.open(image_path) as img:
            img_copy = img.copy()
            img_copy.thumbnail((500, 500))
            buffer = io.BytesIO()
            img_copy.save(buffer, format="PNG", quality=75, optimize=True)
            image_bytes = buffer.getvalue()

        category = job.preprocessing_result.wear_category
        prompt = get_combined_prompt(category=category)
        schema = get_combined_schema(category=category)
        answered_questions = [
            question
            for question in job.analysis_questions
            if question.answer is not None
        ]

        if answered_questions:
            answers_summary = "\n".join(
                f"- Question: {question.question} | User Answer: {question.answer}"
                for question in answered_questions
            )

            prompt += (
                "\n\nPRIOR ACCUMULATED USER ANSWERS FOR THIS ITEM:\n"
                f"{answers_summary}\n"
                "Use these user answers to resolve ambiguity and confirm "
                "garment category/type/bbox."
            )

        analysis_result, image_embeddings = await asyncio.gather(
            analyze_image(prompt=prompt, image_bytes=image_bytes, schema=schema),
            asyncio.to_thread(generate_image_embedding, image_path)

        )
        print(analysis_result)
        if analysis_result.status == LLMStatus.PROCEED and analysis_result.result is not None:
            print("Proceed")
            res = cast(
                WardrobeItemAnalysisResult,
                analysis_result.result,
            )
            doc_dict = res.model_dump()
            doc_dict["owner_id"] = job.owner_id
            doc_dict["category"] = category
            doc_dict["image"] = {
                "original_url": job.cropped_image_url or job.original_image_url or job.image_url,
                "thumbnail_url": build_thumbnail_url(source_url)
            }
            doc = WardrobeItemDocument(**doc_dict)
            doc.image_embeddings = image_embeddings
            doc.text_embeddings = generate_text_embedding(res.description)
            await doc.save()
            job.status = JobStatus.COMPLETED
            job.stage = JobStage.COMPLETED
            job.completed_at = datetime.now(timezone.utc)
            job.analysis_result = analysis_result.model_dump()
            await job.save()

        elif analysis_result.status == LLMStatus.NEEDS_USER_INPUT:
            print("needs user input")
            job.analysis_questions = analysis_result.questions
            job.status = JobStatus.WAITING_FOR_USER
            await job.save()

        else:
            print("failed")
            return await retry_or_fail(
                job=job,
                queue_key=PREPROCESSING_QUEUE_KEY,
                error=(
                    analysis_result.reason
                    or "Analysis rejected image."
                ),
            )

        return job

    except Exception as err:
        return await retry_or_fail(
            job=job,
            queue_key=PREPROCESSING_QUEUE_KEY,
            error=f"Analysis exception: {err}",
        )
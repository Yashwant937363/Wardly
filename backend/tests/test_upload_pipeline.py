from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from PIL import Image
import pytest
from beanie import PydanticObjectId

from app.enums.category import Category
from app.models.image_upload_job import ImageUploadJob, JobStage, JobStatus
from app.models.llm.base import LLMStatus, Question, QuestionType
from app.models.llm.preprocessing import BoundingBox, PreprocessingResponse, PreprocessingResult
from app.pipelines.upload_pipeline import preprocessing_pipeline


def create_test_job(**kwargs):
    job = ImageUploadJob.model_construct(
        id=PydanticObjectId(),
        owner_id="user_test",
        image_url="http://example.com/test.jpg",
        original_image_url="http://example.com/test.jpg",
        stage=JobStage.PREPROCESSING,
        status=JobStatus.QUEUED,
        preprocessing_attempts=0,
        max_attempts=3,
        preprocessing_questions=[],
        answers=[],
        error=[],
        **kwargs,
    )
    return job


@pytest.fixture
def dummy_image_file(tmp_path):
    img_path = tmp_path / "test_image.jpg"
    img = Image.new("RGB", (100, 100), color="red")
    img.save(img_path)
    return img_path


@pytest.mark.asyncio
async def test_preprocessing_pipeline_proceed(dummy_image_file):
    job = create_test_job()

    mock_response = PreprocessingResponse(
        status=LLMStatus.PROCEED,
        reason=None,
        questions=[],
        result=PreprocessingResult(
            item_count=1,
            wear_category=Category.TOPWEAR,
            wear_category_confidence=0.95,
            sub_type="T-shirt",
            sub_type_confidence=0.92,
            bounding_box=BoundingBox(x_min=0.1, y_min=0.1, x_max=0.9, y_max=0.9),
            bbox_confidence=0.9,
        ),
    )

    with patch("app.pipelines.upload_pipeline.download_image", new_callable=AsyncMock, return_value=dummy_image_file), \
         patch("app.pipelines.upload_pipeline.preprocessing_image", new_callable=AsyncMock, return_value=mock_response), \
         patch("app.pipelines.upload_pipeline.crop_and_store_image", new_callable=AsyncMock, return_value="http://example.com/crop.jpg"), \
         patch.object(ImageUploadJob, "save", new_callable=AsyncMock):

        res_job = await preprocessing_pipeline(job)

        assert res_job.stage == JobStage.ANALYSING
        assert res_job.status == JobStatus.QUEUED
        assert res_job.cropped_image_url == "http://example.com/crop.jpg"
        assert res_job.preprocessing_result.wear_category == Category.TOPWEAR


@pytest.mark.asyncio
async def test_preprocessing_pipeline_needs_user_input(dummy_image_file):
    job = create_test_job()

    mock_questions = [
        Question(
            id="garment_type",
            question="Is this a Dhoti or Lungi?",
            type=QuestionType.SINGLE_CHOICE,
            options=["Dhoti", "Lungi"],
        )
    ]
    mock_response = PreprocessingResponse(
        status=LLMStatus.NEEDS_USER_INPUT,
        reason="Ambiguous garment type",
        questions=mock_questions,
        result=None,
    )

    with patch("app.pipelines.upload_pipeline.download_image", new_callable=AsyncMock, return_value=dummy_image_file), \
         patch("app.pipelines.upload_pipeline.preprocessing_image", new_callable=AsyncMock, return_value=mock_response), \
         patch.object(ImageUploadJob, "save", new_callable=AsyncMock):

        res_job = await preprocessing_pipeline(job)

        assert res_job.stage == JobStage.PREPROCESSING
        assert res_job.status == JobStatus.WAITING_FOR_USER
        assert len(res_job.preprocessing_questions) == 1
        assert res_job.preprocessing_questions[0].question == "Is this a Dhoti or Lungi?"

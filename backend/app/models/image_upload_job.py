from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from pymongo import ASCENDING, IndexModel

from app.models.llm.base import Question
from app.models.llm.preprocessing import PreprocessingResult
from app.models.timestamp import TimestampedDocument


class JobStage(str, Enum):
    PREPROCESSING = "preprocessing"
    ANALYSING = "analysing"
    COMPLETED = "completed"


class JobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    WAITING_FOR_USER = "waiting_for_user"
    FAILED = "failed"
    REJECTED = "rejected"
    COMPLETED = "completed"


class ImageUploadJob(TimestampedDocument):
    owner_id: str
    image_url: str
    original_image_url: str | None = None
    cropped_image_url: str | None = None

    stage: JobStage = JobStage.PREPROCESSING
    status: JobStatus = JobStatus.QUEUED

    preprocessing_attempts_left: int = 3
    analysis_attempts_left: int = 3

    preprocessing_questions: list[Question] = Field(default_factory=list)
    analysis_questions: list[Question] = Field(default_factory=list)

    preprocessing_result: PreprocessingResult | None = None
    analysis_result: dict | None = None

    attempts_left: int = 3

    error: list[str] = Field(default_factory=list)

    completed_at: datetime | None = None

    class Settings:
        name = "image_upload_jobs"

        indexes = [
            IndexModel(
                [("completed_at", ASCENDING)],
                expireAfterSeconds=3600,
                name="ttl_session_idx",
            )
        ]
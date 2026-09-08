from datetime import datetime
from enum import Enum
from pydantic import Field
from pymongo import ASCENDING, IndexModel

from app.models.timestamp import TimestampedDocument

class Status(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ImageUploadJob(TimestampedDocument):
    owner_id: str
    image_url: str
    status: Status = Status.QUEUED
    attempts_left: int = 3
    error: list[str] = Field(default_factory=list)
    completed_at: datetime | None = None
    class Settings:
        name = "image_upload_jobs"
        indexes = [
            IndexModel(
                [("completed_at", ASCENDING)],
                expireAfterSeconds=3600,  # Deletes documents 1 hour after created_at
                name="ttl_session_idx"
            )
        ]


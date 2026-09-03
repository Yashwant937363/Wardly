from enum import Enum

from pydantic import Field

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

    class Settings:
        name = "image_upload_jobs"

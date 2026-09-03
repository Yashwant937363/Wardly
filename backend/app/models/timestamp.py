from datetime import datetime, timezone

from beanie import Document
from pydantic import Field


class TimestampedDocument(Document):
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def touch(self):
        self.updated_at = datetime.now(timezone.utc)
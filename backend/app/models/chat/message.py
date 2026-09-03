from datetime import datetime
from typing import Any, Literal

from beanie import Document, PydanticObjectId
from pydantic import Field


class Message(Document):
    conversation_id: PydanticObjectId
    owner_id: PydanticObjectId

    role: Literal["user", "assistant"]

    content: str | None = None

    tool_calls: list[dict[str, Any]] = Field(
        default_factory=list
    )

    tool_results: list[dict[str, Any]] = Field(
        default_factory=list
    )

    created_at: datetime = Field(
        default_factory=datetime.utcnow
    )
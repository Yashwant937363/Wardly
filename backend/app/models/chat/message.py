from datetime import datetime
from typing import Any, Literal

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field


class ToolExecution(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    message: str | None = None
    result: dict[str, Any] = Field(default_factory=dict)


class Message(Document):
    conversation_id: PydanticObjectId
    owner_id: PydanticObjectId

    role: Literal["user", "assistant"]

    content: str | None = None

    tool_calls: list[ToolExecution] = Field(
        default_factory=list
    )

    created_at: datetime = Field(
        default_factory=datetime.utcnow
    )

    class Settings:
        name = "messages"
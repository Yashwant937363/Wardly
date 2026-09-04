from datetime import datetime
from typing import Any, Generic, Literal, TypeVar

from beanie import PydanticObjectId
from pydantic import BaseModel, Field

T = TypeVar("T")


class AgentToolResult(BaseModel, Generic[T]):
    tool: str
    data: T


class ToolExecutionResponse(BaseModel):
    id: str
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    message: str | None = None
    result: dict[str, Any] = Field(default_factory=dict)


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    owner_id: str
    role: Literal["user", "assistant"]
    content: str | None = None
    tool_calls: list[ToolExecutionResponse] = Field(
        default_factory=list
    )
    created_at: datetime


class AgentResponse(BaseModel):
    conversation_id: PydanticObjectId
    messages: list[MessageResponse] = Field(
        default_factory=list
    )
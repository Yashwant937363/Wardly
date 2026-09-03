from typing import Generic, TypeVar

from beanie import PydanticObjectId
from pydantic import BaseModel, Field

T = TypeVar("T")
class AgentToolResult(BaseModel, Generic[T]):
    tool: str
    data: T


class AgentResponse(BaseModel):
    conversation_id: PydanticObjectId
    message: str
    data: list[AgentToolResult] = Field(default_factory=list)
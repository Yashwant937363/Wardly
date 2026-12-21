from enum import Enum
from typing import Generic, TypeVar

from pydantic import BaseModel, Field


class LLMStatus(str, Enum):
    PROCEED = "proceed"
    NEEDS_USER_INPUT = "needs_user_input"
    FAILED = "failed"
    REJECTED = "rejected"


class QuestionType(str, Enum):
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"
    TEXT = "text"


class Question(BaseModel):
    id: str
    question: str
    type: QuestionType
    options: list[str] | None = None
    answer: str | list[str] | None = None
    reason: str | None = None

ResultT = TypeVar("ResultT", bound=BaseModel)

class LLMResponse(BaseModel, Generic[ResultT]):
    status: LLMStatus
    reason: str | None = None
    result: ResultT | None = None
    questions: list[Question] = Field(default_factory=list)
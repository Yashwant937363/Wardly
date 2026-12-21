from pydantic import BaseModel, Field

from app.enums.category import Category
from app.models.llm.base import LLMResponse


class BoundingBox(BaseModel):
    x_min: float
    y_min: float
    x_max: float
    y_max: float


class PreprocessingResult(BaseModel):

    wear_category: Category
    wear_category_confidence: float 

    sub_type: str
    sub_type_confidence: float 

    bounding_box: BoundingBox 
    bbox_confidence: float


class PreprocessingResponse(LLMResponse[PreprocessingResult]):
    pass
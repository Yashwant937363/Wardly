from typing import Any
from beanie import PydanticObjectId
from pydantic import BaseModel, ConfigDict, Field

from app.models.wardrobe_item.colors import Colors
from app.models.wardrobe_item.confidence_score import ConfidenceScores
from app.models.wardrobe_item.image_info import ImageInfo

class WardrobeItemResponse(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True
    )

    id: PydanticObjectId = Field(alias="_id")
    owner_id: str
    name: str
    category: str
    subType: str | None = None
    colors: Colors
    material: str
    season: list[str] = []
    occasion: list[str] = []
    image: ImageInfo
    confidence: ConfidenceScores | None = None
    metadata: dict[str, Any] = {}
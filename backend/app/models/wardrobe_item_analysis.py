from typing import Type

from pydantic import BaseModel, create_model

from app.models.wardrobe_item.confidence_score import ConfidenceScores
from app.models.wardrobe_schema import Category, Colors, ConfidenceScores, get_metadata_class

class WardrobeItemAnalysis(BaseModel):
    name: str
    subType: str | None = None

    colors: Colors
    material: str

    season: list[str] = []
    occasion: list[str] = []

    confidence: ConfidenceScores | None = None

_COMBINED_SCHEMA_CACHE: dict[Category, Type[BaseModel]] = {}

def get_combined_schema(category: Category) -> Type[BaseModel]:
    if category in _COMBINED_SCHEMA_CACHE:
        return _COMBINED_SCHEMA_CACHE[category]

    metadata_cls = get_metadata_class(category)  # may be None for Innerwear/Headwear
    if metadata_cls is not None:
        combined = create_model(
            f"Combined{category.value.replace(' ', '')}Analysis",
            metadata=(metadata_cls, ...),
            __base__=WardrobeItemAnalysis,
        )
    else:
        combined = WardrobeItemAnalysis

    _COMBINED_SCHEMA_CACHE[category] = combined
    return combined
from typing import Type

from pydantic import BaseModel, create_model

from app.models.llm.base import LLMResponse
from app.models.wardrobe_schema import (
    Category,
    Colors,
    ConfidenceScores,
    get_metadata_class,
)


class WardrobeItemAnalysisResult(BaseModel):
    name: str
    subType: str | None = None

    colors: Colors
    material: str

    season: list[str] = []
    occasion: list[str] = []
    confidence: ConfidenceScores | None = None
    description: str


class WardrobeItemAnalysis(LLMResponse[WardrobeItemAnalysisResult]):
    pass


_COMBINED_SCHEMA_CACHE: dict[Category, Type[LLMResponse]] = {}


def get_combined_schema(category: Category) -> Type[LLMResponse]:
    if category in _COMBINED_SCHEMA_CACHE:
        return _COMBINED_SCHEMA_CACHE[category]

    metadata_cls = get_metadata_class(category)

    if metadata_cls is not None:
        # First extend the RESULT model
        combined_result = create_model(
            f"Combined{category.value.replace(' ', '')}AnalysisResult",
            metadata=(metadata_cls, ...),
            __base__=WardrobeItemAnalysisResult,
        )

        # Then use that result model inside the RESPONSE model
        combined = create_model(
            f"Combined{category.value.replace(' ', '')}Analysis",
            result=(combined_result | None, None),
            __base__=LLMResponse,
        )
    else:
        combined = WardrobeItemAnalysis

    _COMBINED_SCHEMA_CACHE[category] = combined

    return combined
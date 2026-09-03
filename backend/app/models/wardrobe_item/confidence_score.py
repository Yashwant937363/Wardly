from pydantic import BaseModel, ConfigDict


class ConfidenceScores(BaseModel):
    """
    Loose by design: named fields for the common ones, but extra="allow"
    lets category-specific confidence scores (heelHeight, frameShape,
    buckleType, ...) pass through without needing a new field defined
    for every possible attribute — mirrors the TS index signature
    `[key: string]: number | undefined`.
    """

    model_config = ConfigDict(extra="allow")

    overall: float | None = None
    category: float | None = None
    color: float | None = None
    fabric: float | None = None
    pattern: float | None = None
    fit: float | None = None

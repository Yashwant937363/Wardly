from pydantic import BaseModel


class ImageInfo(BaseModel):
    original_url: str
    thumbnail_url: str
    segmented_url: str | None = None
    
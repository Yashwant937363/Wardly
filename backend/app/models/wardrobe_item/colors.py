from pydantic import BaseModel

class ColorInfo(BaseModel):
    name: str  # "Navy Blue" | "Maroon" | "Off-white"
    rgb: tuple[int, int, int]  # (28, 45, 92)
    percentage: int  # 0-100, how much of the item this color covers


class Colors(BaseModel):
    dominant: list[ColorInfo]
    primary_color_family: str  # "Blue" | "Red" | "Neutral" | "Black"
    secondary_color_family: str | None = None
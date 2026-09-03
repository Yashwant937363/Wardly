from pydantic import BaseModel

class TopwearMetadata(BaseModel):
    sleeveType: str  # "Full" | "Half" | "Sleeveless" | "3-quarter"
    neckline: str  # "Round" | "V-neck" | "Collar" | "Boat neck"
    fit: str  # "Slim" | "Loose" | "Regular"
    pattern: str  # "Striped" | "Solid" | "Printed" | "Checked"
    length: str  # "Regular" | "Crop" | "Longline"


class BottomwearMetadata(BaseModel):
    fit: str  # "Skinny" | "Straight" | "Wide" | "Bootcut"
    length: str  # "Full" | "Capri" | "Shorts" | "Cropped"
    waistRise: str  # "High" | "Mid" | "Low"
    closure: list[str] = []  # ["Drawstring", "Elastic"] — can co-occur


class DresswearMetadata(BaseModel):
    length: str  # "Midi" | "Mini" | "Maxi"
    neckline: str  # "Halter" | "Round" | "Off-shoulder"
    sleeveType: str  # "Sleeveless" | "Full" | "Half"
    fit: str  # "A-line" | "Bodycon" | "Flowy"


class DrapewearMetadata(BaseModel):
    drapeType: str  # "Saree" | "Lehenga" | "Half-saree"
    blouseIncluded: bool
    workType: str  # "Zari" | "Plain" | "Embroidered" | "Printed"
    fabricWeight: str  # "Heavy" | "Light"


class OuterwearMetadata(BaseModel):
    closureType: str  # "Zip" | "Button" | "Open"
    warmthLevel: str  # "Medium" | "Light" | "Heavy"


class InnerwearMetadata(BaseModel):
    pass  # no extra fields


class FootwearMetadata(BaseModel):
    heelHeight: str  # "Flat" | "Low" | "Medium" | "High"
    closureType: str  # "Laces" | "Velcro" | "Slip-on" | "Buckle"
    soleType: str  # "Rubber" | "Leather" | "Foam"


class HosieryMetadata(BaseModel):
    length: str  # "Knee-high" | "Ankle" | "Thigh-high"
    thickness: str  # "Sheer" | "Regular" | "Thermal"


class HeadwearMetadata(BaseModel):
    pass  # no extra fields yet beyond subType/common


class EyewearMetadata(BaseModel):
    frameShape: str  # "Cat-eye" | "Round" | "Square" | "Aviator"
    lensType: str  # "Sunglasses" | "Prescription" | "Blue-light"


class EarwearMetadata(BaseModel):
    closure: str  # "Push-back" | "Screw-back" | "Hook"


class NeckwearMetadata(BaseModel):
    length: str  # "Choker" | "Medium" | "Long"


class WristwearMetadata(BaseModel):
    strapMaterial: str | None = None  # "Leather" | "Metal" | "Fabric" (watches only)


class AnklewearMetadata(BaseModel):
    hasBells: bool


class BagsMetadata(BaseModel):
    strapType: str  # "Crossbody" | "Handheld" | "Shoulder"
    compartments: str  # "Multiple" | "Single"


class WaistwearMetadata(BaseModel):
    buckleType: str  # "Pin" | "Magnetic" | "Hook"
    adjustable: bool


__all__ = [
    "TopwearMetadata",
    "BottomwearMetadata",
    "DresswearMetadata",
    "DrapewearMetadata",
    "OuterwearMetadata",
    "InnerwearMetadata",
    "FootwearMetadata",
    "HosieryMetadata",
    "HeadwearMetadata",
    "EyewearMetadata",
    "EarwearMetadata",
    "NeckwearMetadata",
    "WristwearMetadata",
    "AnklewearMetadata",
    "BagsMetadata",
    "WaistwearMetadata",
]

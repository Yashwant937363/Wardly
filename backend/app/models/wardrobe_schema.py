"""
Wardrobe item schema — Pydantic parallel of the TypeScript version.

Design notes (mirrors the TS file's reasoning):
1. `category` is a Literal per subclass, not a free string — this is what
   drives the discriminated union below (Pydantic uses Field(discriminator=...)
   the same way TS uses the literal to narrow which `metadata` shape applies).
   Every other classification field is `str`, since an AI model or a user
   could produce a value that wasn't anticipated.
2. Fields that repeat across categories (e.g. "type": Jacket/Sneakers/
   Necklace/Payal/Tote/Belt) live on the shared `subType` field instead of
   being redefined inside every metadata block.
3. `embedding` is present here (was missing in the TS draft) — the 512-dim
   FashionCLIP vector every vector-search query depends on.
4. `fashion_metadata` is intentionally NOT reintroduced. weather/layering/
   dress_code/compatible_* were dropped earlier because neither the model
   nor the user can reliably determine them — only `season` and `occasion`
   remain, both as top-level fields.
5. No standalone `id` field — MongoDB's own `_id` is the document's
   identity. This model represents what gets BUILT before insertion;
   `_id` gets attached by pymongo at insert time, same as the current
   save_wardrobe_item().
6. Only RGB is stored for color, not RGB+HSV+hex — one format is enough,
   storing the same color three ways just bloats every document.
7. user_metadata (favorite/rating/laundry/purchase/usage) is deliberately
   OMITTED for this phase — scope right now is outfit suggestion only,
   not full wardrobe management. Add it back when that phase starts.
8. Any field that can genuinely hold more than one value at once (e.g. a
   pant with both a drawstring AND an elastic waist) is a list[str], not
   a single str — matches the TS array fields exactly.
"""


from typing import Annotated, Literal, Type, Union

from pydantic import BaseModel, ConfigDict, Field

from app.enums.category import Category
from app.models.wardrobe_item.colors import ColorInfo, Colors
from app.models.wardrobe_item.confidence_score import ConfidenceScores
from app.models.wardrobe_item.image_info import ImageInfo

# ---------- Shared Types ----------









# ---------- Shared Base (every item has these) ----------


class WardrobeItemBase(BaseModel):
    name: str  # "Blue Denim Jacket"
    subType: str | None = None  # "Jacket" | "Tote" | "Necklace" | "Payal"

    colors: Colors
    material: str  # "Denim" | "Sterling Silver" | "Cotton"

    season: list[str] = []  # ["Winter", "Monsoon"]
    occasion: list[str] = []  # ["Casual", "Party"]

    image: ImageInfo
    confidence: ConfidenceScores | None = None

    embedding: list[float]  # 512-dim FashionCLIP image embedding


# ---------- Category-Specific Metadata ----------
# Moved to app.models.item_meta
from app.models.item_meta import *



def get_metadata_class(wear_category: Category) -> Type[BaseModel]:
    """Return the Pydantic metadata model corresponding to a given wear_category."""
    mapping: dict[Category, Type[BaseModel]] = {
        Category.TOPWEAR: TopwearMetadata,
        Category.BOTTOMWEAR: BottomwearMetadata,
        Category.DRESSWEAR: DresswearMetadata,
        Category.DRAPEWEAR: DrapewearMetadata,
        Category.OUTERWEAR: OuterwearMetadata,
        Category.INNERWEAR: InnerwearMetadata,
        Category.FOOTWEAR: FootwearMetadata,
        Category.HOSIERY: HosieryMetadata,
        Category.HEADWEAR: HeadwearMetadata,
        Category.EYEWEAR: EyewearMetadata,
        Category.EARWEAR: EarwearMetadata,
        Category.NECKWEAR: NeckwearMetadata,
        Category.WRISTWEAR: WristwearMetadata,
        Category.ANKLEWEAR: AnklewearMetadata,
        Category.BAGS: BagsMetadata,
        Category.WAISTWEAR: WaistwearMetadata,
    }

    metadata_class = mapping.get(wear_category)
    if metadata_class is None:
        raise ValueError(f"No metadata class registered for wear_category: {wear_category}")

    return metadata_class
# ---------- Discriminated Union of All Category Items ----------
# Each subclass pairs a category with its matching metadata shape.
# Field(discriminator="category") is Pydantic's equivalent of TS
# narrowing a union by a literal field.


class TopwearItem(WardrobeItemBase):
    category: Literal[Category.TOPWEAR] = Category.TOPWEAR
    metadata: TopwearMetadata


class BottomwearItem(WardrobeItemBase):
    category: Literal[Category.BOTTOMWEAR] = Category.BOTTOMWEAR
    metadata: BottomwearMetadata


class DresswearItem(WardrobeItemBase):
    category: Literal[Category.DRESSWEAR] = Category.DRESSWEAR
    metadata: DresswearMetadata


class DrapewearItem(WardrobeItemBase):
    category: Literal[Category.DRAPEWEAR] = Category.DRAPEWEAR
    metadata: DrapewearMetadata


class OuterwearItem(WardrobeItemBase):
    category: Literal[Category.OUTERWEAR] = Category.OUTERWEAR
    metadata: OuterwearMetadata


class InnerwearItem(WardrobeItemBase):
    category: Literal[Category.INNERWEAR] = Category.INNERWEAR
    metadata: InnerwearMetadata = InnerwearMetadata()


class FootwearItem(WardrobeItemBase):
    category: Literal[Category.FOOTWEAR] = Category.FOOTWEAR
    metadata: FootwearMetadata


class HosieryItem(WardrobeItemBase):
    category: Literal[Category.HOSIERY] = Category.HOSIERY
    metadata: HosieryMetadata


class HeadwearItem(WardrobeItemBase):
    category: Literal[Category.HEADWEAR] = Category.HEADWEAR
    metadata: HeadwearMetadata = HeadwearMetadata()


class EyewearItem(WardrobeItemBase):
    category: Literal[Category.EYEWEAR] = Category.EYEWEAR
    metadata: EyewearMetadata


class EarwearItem(WardrobeItemBase):
    category: Literal[Category.EARWEAR] = Category.EARWEAR
    metadata: EarwearMetadata


class NeckwearItem(WardrobeItemBase):
    category: Literal[Category.NECKWEAR] = Category.NECKWEAR
    metadata: NeckwearMetadata


class WristwearItem(WardrobeItemBase):
    category: Literal[Category.WRISTWEAR] = Category.WRISTWEAR
    metadata: WristwearMetadata


class AnklewearItem(WardrobeItemBase):
    category: Literal[Category.ANKLEWEAR] = Category.ANKLEWEAR
    metadata: AnklewearMetadata


class BagsItem(WardrobeItemBase):
    category: Literal[Category.BAGS] = Category.BAGS
    metadata: BagsMetadata


class WaistwearItem(WardrobeItemBase):
    category: Literal[Category.WAISTWEAR] = Category.WAISTWEAR
    metadata: WaistwearMetadata


def get_item_class(wear_category: Category) -> Type[WardrobeItemBase]:
    """Return the Pydantic wardrobe item model corresponding to a given wear_category."""
    mapping: dict[Category, Type[WardrobeItemBase]] = {
        Category.TOPWEAR: TopwearItem,
        Category.BOTTOMWEAR: BottomwearItem,
        Category.DRESSWEAR: DresswearItem,
        Category.DRAPEWEAR: DrapewearItem,
        Category.OUTERWEAR: OuterwearItem,
        Category.INNERWEAR: InnerwearItem,
        Category.FOOTWEAR: FootwearItem,
        Category.HOSIERY: HosieryItem,
        Category.HEADWEAR: HeadwearItem,
        Category.EYEWEAR: EyewearItem,
        Category.EARWEAR: EarwearItem,
        Category.NECKWEAR: NeckwearItem,
        Category.WRISTWEAR: WristwearItem,
        Category.ANKLEWEAR: AnklewearItem,
        Category.BAGS: BagsItem,
        Category.WAISTWEAR: WaistwearItem,
    }

    item_class = mapping.get(wear_category)
    if item_class is None:
        raise ValueError(
            f"No item class registered for wear_category: {wear_category}"
        )

    return item_class

WardrobeItem = Annotated[
    Union[
        TopwearItem,
        BottomwearItem,
        DresswearItem,
        DrapewearItem,
        OuterwearItem,
        InnerwearItem,
        FootwearItem,
        HosieryItem,    
        HeadwearItem,
        EyewearItem,
        EarwearItem,
        NeckwearItem,
        WristwearItem,
        AnklewearItem,
        BagsItem,
        WaistwearItem,
    ],
    Field(discriminator="category"),
]


class WardrobeItemAdapter(BaseModel):
    """
    Wrap WardrobeItem so it can be validated directly, e.g.:
        item = WardrobeItemAdapter.model_validate(some_dict).root
    Needed because a bare Annotated[Union[...], Field(discriminator=...)]
    isn't itself a BaseModel you can call .model_validate() on directly
    in every Pydantic v2 usage pattern.
    """

    root: WardrobeItem


from beanie import Document
from typing import Any

class WardrobeItemDocument(Document):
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
    embedding: list[float] = []
    metadata: dict[str, Any] = {}

    class Settings:
        name = "wardrobe_items"
        indexes = [
            "owner_id",
            "category",
        ]


# =========================================
# USAGE EXAMPLE (mirrors the TS file's examples)
# =========================================

if __name__ == "__main__":
    jacket = OuterwearItem(
        name="Blue Denim Jacket",
        subType="Jacket",
        colors=Colors(
            dominant=[
                ColorInfo(name="Denim Blue", rgb=(55, 78, 110), percentage=95),
                ColorInfo(name="White", rgb=(245, 245, 245), percentage=5),
            ],
            primary_color_family="Blue",
        ),
        material="Denim",
        season=["Winter", "Monsoon"],
        occasion=["Casual"],
        image=ImageInfo(
            original_url="https://example.com/jacket-original.jpg",
            thumbnail_url="https://example.com/jacket-thumb.jpg",
            segmented_url="https://example.com/jacket-segmented.png",
        ),
        confidence=ConfidenceScores(overall=0.95, category=0.99, color=0.97, fabric=0.9),
        embedding=[0.0] * 512,
        metadata=OuterwearMetadata(closureType="Zip", warmthLevel="Medium"),
    )
    print(jacket.model_dump_json(indent=2))

    # Structural mistakes are still caught — putting Drapewear's metadata
    # shape on a Footwear item fails validation, same guarantee as the TS
    # version, just enforced at runtime instead of compile time.
    try:
        FootwearItem(
            name="bad item",
            colors=jacket.colors,
            material="x",
            image=jacket.image,
            embedding=[0.0] * 512,
            metadata=DrapewearMetadata(  # type: ignore[arg-type]
                drapeType="Saree", blouseIncluded=True, workType="Plain", fabricWeight="Light"
            ),
        )
    except Exception as e:
        print(f"\nExpected validation failure: {e}")
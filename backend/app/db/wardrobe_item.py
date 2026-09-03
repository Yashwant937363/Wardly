import time
from app.models.image_upload_job import ImageUploadJob
from app.models.wardrobe_item_response import WardrobeItemResponse
from app.models.wardrobe_schema import WardrobeItemDocument

async def save_wardrobe_item(document: dict) -> WardrobeItemDocument:
    t0 = time.time()
    item_doc = WardrobeItemDocument(**document)
    await item_doc.insert()
    print(f"save document: {time.time() - t0:.2f}s")
    return item_doc

async def get_items(owner_id: str) -> list[WardrobeItemResponse]:
    """
    Retrieve wardrobe items.
    If owner_id is provided, filters items by owner_id; otherwise returns all items.
    """
    
    return await WardrobeItemDocument.find(
        WardrobeItemDocument.owner_id == owner_id
    ).project(WardrobeItemResponse).to_list()

async def get_pending_items(owner_id: str) -> list[ImageUploadJob]:
    return await ImageUploadJob.find(
        WardrobeItemDocument.owner_id == owner_id
    ).to_list()
    


def _get_wardrobe_collection():
    """Returns Motor collection for WardrobeItemDocument."""
    return WardrobeItemDocument.get_pymongo_collection()
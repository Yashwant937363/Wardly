import time
from app.models.image_upload_job import ImageUploadJob
from app.models.wardrobe_item_response import WardrobeItemResponse
from app.models.wardrobe_schema import WardrobeItemDocument

async def save_wardrobe_item(document: WardrobeItemDocument) -> WardrobeItemDocument:
    await document.insert()
    return document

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
        ImageUploadJob.owner_id == owner_id
    ).to_list()
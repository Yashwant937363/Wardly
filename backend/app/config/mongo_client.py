import os
from typing import Any
from bson import ObjectId
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.models.chat.message import Message

# Compatibility fix for Beanie 2.2.0 with Motor 3.7+ / PyMongo 4.17+
if not hasattr(AsyncIOMotorClient, "append_metadata"):
    AsyncIOMotorClient.append_metadata = lambda self, *args, **kwargs: None # type: ignore

from app.models.chat.conversation import Conversation
from app.models.image_upload_job import ImageUploadJob
from app.models.user import User
from app.models.wardrobe_schema import WardrobeItemDocument
from app.models.api_key import ApiKeyDocument
from app.models.token_usage import TokenUsageDocument

MONGODB_URI = os.getenv("MONGODB_URI")

motor_client: AsyncIOMotorClient | None = None
db = None

async def init_db() -> None:
    """Initialize Motor client and Beanie document models."""
    global motor_client, db
    mongodb_uri = os.getenv("MONGODB_URI")
    if not mongodb_uri:
        raise RuntimeError("MONGODB_URI environment variable is not set.")
    
    motor_client = AsyncIOMotorClient(mongodb_uri)
    # Use database specified in URI or default to 'wardly'
    try:
        db = motor_client.get_default_database()
    except Exception:
        db = motor_client["wardly"]

    if db is None or db.name == "test":
        db = motor_client["wardly"]

    await init_beanie(
        database=db, # type: ignore
        document_models=[
            User,
            WardrobeItemDocument,
            ApiKeyDocument,
            TokenUsageDocument,
            ImageUploadJob,
            Conversation,
            Message
        ],
    )
    print(f"[mongo_client] Beanie initialized with database: {db.name}")

async def close_db() -> None:
    """Close the MongoDB connection."""
    global motor_client

    if motor_client is not None:
        motor_client.close()
        motor_client = None

    print("[mongo_client] MongoDB connection closed.")

def _mongo_safe(value: Any) -> Any:
    """
    Recursively convert bson.ObjectId into JSON-safe types before
    handing a document back to FastAPI's response encoder.
    """
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return {k: _mongo_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_mongo_safe(v) for v in value]
    return value

from beanie import Document, PydanticObjectId

from app.models.timestamp import TimestampedDocument


class Conversation(TimestampedDocument):
    owner_id: PydanticObjectId
    title: str
    
    class Settings:
        name = "conversations"
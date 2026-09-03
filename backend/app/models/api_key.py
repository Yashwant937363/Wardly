from typing import Any
from beanie import Document

class ApiKeyDocument(Document):
    label: str
    active: bool = True
    usage: dict[str, Any] = {}

    class Settings:
        name = "api_keys"
        indexes = [
            "label",
            "active",
        ]

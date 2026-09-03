from datetime import datetime, timezone
from beanie import Document

class TokenUsageDocument(Document):
    key_label: str
    model: str
    function: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    timestamp: datetime = datetime.now(timezone.utc)

    class Settings:
        name = "token_usage"
        indexes = [
            "timestamp",
            "model",
            "key_label",
            "function",
        ]

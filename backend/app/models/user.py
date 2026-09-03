from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from bson import ObjectId

class Style(str, Enum):
    CASUAL = "casual"
    FORMAL = "formal"
    STREETWEAR = "streetwear"
    ETHNIC = "ethnic"
    SPORTSWEAR = "sportswear"

class StylePreferences(BaseModel):
    styles: list[Style] = []

    favorite_colors: list[str] = []

class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    NON_BINARY = "non_binary"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"

class Plan(str,Enum):
    FREE = "free"
    PRO = "pro"

class UserRole(str,Enum):
    USER = "user"
    ADMIN = "admin"


class AuthProvider(str,Enum):
    GOOGLE = "google"
    GITHUB = "github"


from beanie import Document

class User(Document):
    email: EmailStr
    username: str
    avatar_url: str | None = None
    gender: Gender | None = None
    style_preferences: StylePreferences = StylePreferences()
    provider: AuthProvider
    provider_user_id: str
    role: UserRole = UserRole.USER
    plan: Plan = Plan.FREE
    created_at: datetime
    updated_at: datetime

    class Settings:
        name = "users"
        indexes = [
            "email",
            [("provider", 1), ("provider_user_id", 1)],
        ]

class UploadUser(BaseModel):
    """use this model on signup"""
    email: EmailStr
    username: str
    avatar_url: str | None = None
    gender: Gender | None = None
    style_preferences: StylePreferences = StylePreferences()
    provider: AuthProvider
    provider_user_id: str
    role: UserRole = UserRole.USER
    plan: Plan = Plan.FREE
    created_at: datetime
    updated_at: datetime


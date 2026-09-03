from datetime import datetime, timezone
from typing import Any, Mapping

from app.models.user import AuthProvider, Plan, UploadUser, User, UserRole

async def get_or_create_user(google_payload: Mapping[str, Any]) -> User:
    google_id = google_payload["sub"]
    email = google_payload["email"]
    picture = google_payload.get("picture")
    username = google_payload["name"]

    user = await User.find_one(
        User.provider == AuthProvider.GOOGLE,
        User.provider_user_id == google_id,
    )

    now = datetime.now(timezone.utc)

    if user is None:
        user = User(
            email=email,
            username=username,
            avatar_url=picture,
            provider=AuthProvider.GOOGLE,
            provider_user_id=google_id,
            role=UserRole.USER,
            plan=Plan.FREE,
            created_at=now,
            updated_at=now,
        )
        await user.insert()
    else:
        user.updated_at = now
        user.avatar_url = picture
        await user.save()

    return user
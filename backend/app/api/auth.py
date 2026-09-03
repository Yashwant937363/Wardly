
import asyncio
from datetime import datetime, timedelta, timezone
import os

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.db.user import get_or_create_user
from app.models.user import Plan, UploadUser, User, UserRole
from app.services import key_manager, mongo_client
from google.oauth2 import id_token
from google.auth.transport import requests
from app.services.jwt import create_access_token, verify_access_token
from app.models.user import AuthProvider

GOOGLE_CLIENT_ID = os.getenv("AUTH_GOOGLE_ID")

router = APIRouter(prefix="/auth")

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: User

class GoogleLoginRequest(BaseModel):
    id_token: str


@router.post("/google", response_model=AuthResponse)
async def google_login(payload: GoogleLoginRequest):
    try:
        google_payload = id_token.verify_oauth2_token(
            payload.id_token,
            requests.Request(),
            GOOGLE_CLIENT_ID,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google ID token",
        )

    user = await get_or_create_user(google_payload=google_payload)

    

    access_token = create_access_token(
        {
            "email": user.email,
        }
    )

    return AuthResponse(
        access_token=access_token,
        user=user,
    )

@router.get("/", response_model=User)
async def get_current_user(token: str) -> User:
    try:
        payload = verify_access_token(token)
        email: str = payload.email
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    user = await User.find_one(User.email == email)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import jwt
from pydantic import BaseModel

from app.models.user import User
from app.util.validate import validate_data

SECRET_KEY = "your-super-secret-key"  # Move this to .env
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 43800



def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.
    """

    to_encode = data.copy()

    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    to_encode.update(
        {
            "exp": expire,
            "iat": datetime.now(timezone.utc),
        }
    )

    encoded_jwt = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    return encoded_jwt


class TokenData(BaseModel): 
    email:str

def verify_access_token(token:str) -> TokenData:
    data = jwt.decode(token, SECRET_KEY, ALGORITHM)
    return validate_data(data, TokenData)
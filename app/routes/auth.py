"""
Auth routes — local username/password authentication using Piccolo BaseUser.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from piccolo.apps.user.tables import BaseUser

from app.config import settings
import jwt
import time

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str


def _create_token(user_id: int) -> str:
    payload = {
        "user_id": user_id,
        "exp": int(time.time()) + 86400 * 7,  # 7 days
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest):
    user_id = await BaseUser.login(username=req.username, password=req.password)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = _create_token(user_id)
    return LoginResponse(token=token)

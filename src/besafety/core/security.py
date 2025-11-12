from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

from besafety.core.config import settings

password_hash = PasswordHash.recommended()


def create_access_token(subject: Any, provider: str | None = "local") -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    to_encode = {
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "scope": "access_token",
        "sub": str(subject),
        "provider": provider or "local",
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.algorithm)


def create_refresh_token(subject: Any, provider: str | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.refresh_token_expire_days or 30
    )
    to_encode = {
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "scope": "refresh_token",
        "sub": str(subject),
        "provider": provider or "local",
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.algorithm)


def create_tokens(subject: Any, provider: str | None = None) -> dict:
    return {
        "access_token": create_access_token(subject, provider),
        "refresh_token": create_refresh_token(subject, provider),
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
    }


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return password_hash.hash(password)

from enum import Enum
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class Provider(str, Enum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"
    APPLE = "apple"


class OAuthUserInfo(BaseModel):
    email: EmailStr
    name: str | None = None  # ← full display name
    full_name: str | None = None  # ← full display name
    sub: str  # ← provider's unique user ID (MUST HAVE)
    provider: Provider
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True)  # debug only

    class Config:
        from_attributes = True
        populate_by_name = True  # allows alias lookup


class AuthCallbackResponse(BaseModel):
    access_token: str
    refresh_token: str
    redirect_to: str = "/dashboard"

    def to_redirect_url(self, base_url: str) -> str:
        """Generate secure, encoded redirect URL"""
        import urllib.parse

        params = self.model_dump()
        return f"{base_url}?{urllib.parse.urlencode(params)}"

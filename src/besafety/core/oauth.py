import logging
from typing import Any

import jwt
from authlib.integrations.starlette_client import OAuth
from fastapi import HTTPException, Request
from itsdangerous import URLSafeTimedSerializer

from besafety.core.config import settings
from besafety.schemas.oauth import OAuthUserInfo, Provider

logger = logging.getLogger(__name__)

oauth = OAuth()

# Used to serialize/deserialize state (prevents CSRF)
serializer = URLSafeTimedSerializer(settings.SECRET_KEY)

# Register providers with best practices
oauth.register(
    name="google",
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile",
        "prompt": "select_account",
        "nonce": lambda: serializer.dumps({"provider": "google"}),
    },
)

oauth.register(
    name="microsoft",
    client_id=settings.MICROSOFT_CLIENT_ID,
    client_secret=settings.MICROSOFT_CLIENT_SECRET,
    server_metadata_url="https://login.microsoftonline.com/common/v2.0/.well-known/openid-configuration",
    client_kwargs={
        "scope": "openid email profile User.Read",
        "code_challenge_method": "S256",
        "validate_iss": False,
        "claims_options": {
            "iss": {"essential": True, "validate": False},  # ← DISABLE ISS VALIDATION
        },
    },
)


# Apple needs manual config + signed client_secret
def _apple_jwt_client_secret():
    import datetime

    import jwt

    now = datetime.datetime.utcnow()
    claims = {
        "iss": settings.APPLE_TEAM_ID,
        "iat": now,
        "exp": now + datetime.timedelta(minutes=5),
        "aud": "https://appleid.apple.com",
        "sub": settings.APPLE_CLIENT_ID,
    }
    headers = {"kid": settings.APPLE_KEY_ID}
    return jwt.encode(
        claims,
        settings.APPLE_PRIVATE_KEY,  # PEM string with -----BEGIN PRIVATE KEY-----
        algorithm="ES256",
        headers=headers,
    )


oauth.register(
    name="apple",
    client_id=settings.APPLE_CLIENT_ID,
    client_secret=_apple_jwt_client_secret,  # callable
    authorize_url="https://appleid.apple.com/auth/authorize",
    access_token_url="https://appleid.apple.com/auth/token",
    client_kwargs={"scope": "name email"},
)


class BaseOAuthParser:
    """Base class for provider-specific parsing"""

    provider: Provider

    async def parse(
        self,
        client: OAuth,
        token: dict[str, Any],
        request: Request,
    ) -> OAuthUserInfo:
        raise NotImplementedError


class GoogleOAuthParser(BaseOAuthParser):
    provider = Provider.GOOGLE

    async def parse(
        self, client: OAuth, token: dict[str, Any], request: Request
    ) -> OAuthUserInfo:
        info = token.get("userinfo") or {}
        return OAuthUserInfo(
            email=info["email"],
            name=info.get("name"),  # ← use `name`, not `full_name`
            sub=info["sub"],  # ← CRITICAL: unique ID
            provider=self.provider,
            raw=info,
        )


class MicrosoftOAuthParser(BaseOAuthParser):
    provider = Provider.MICROSOFT

    async def parse(
        self, client: OAuth, token: dict[str, Any], request: Request
    ) -> OAuthUserInfo:
        # Use full token dict
        user_info = await client.userinfo(token=token)
        logger.info(f"{user_info}")

        # SAFELY extract email
        email = user_info.get("mail") or user_info.get("email")
        if not email:
            raise HTTPException(
                status_code=400, detail="Email not provided by Microsoft"
            )

        # SAFELY extract name
        name = f"{user_info.get('given_name')} {user_info.get('family_name')}".strip()

        return OAuthUserInfo(
            email=email,
            name=name or user_info["name"],
            sub=user_info["sub"],
            provider=self.provider,
            raw=user_info,
        )


class AppleOAuthParser(BaseOAuthParser):
    provider = Provider.APPLE

    async def parse(
        self, client: OAuth, token: dict[str, Any], request: Request
    ) -> OAuthUserInfo:
        id_token = token["id_token"]
        payload = jwt.decode(id_token, options={"verify_signature": False})

        # Apple sends name in POST body as JSON: {"user": {"name": {"firstName": ..., "lastName": ...}}}
        # But FastAPI parses it into query_params as:
        # user=%7B%22name%22%3A%7B%22firstName%22%3A%22John%22%7C...
        # So we check both raw and decoded
        first_name = None
        last_name = None

        # Method 1: Direct query params (some libs)
        first_name = request.query_params.get("firstName")
        last_name = request.query_params.get("lastName")

        # Method 2: Apple sends `user` param on first login
        if not first_name and "user" in request.query_params:
            import json

            try:
                user_json = json.loads(request.query_params["user"])
                first_name = user_json.get("name", {}).get("firstName")
                last_name = user_json.get("name", {}).get("lastName")
            except:
                pass

        name = f"{first_name or ''} {last_name or ''}".strip() or None

        return OAuthUserInfo(
            email=payload.get("email") or "",
            name=name,
            sub=payload["sub"],
            provider=self.provider,
            raw={**payload, "first_name": first_name, "last_name": last_name},
        )


# Registry - ADD NEW PROVIDERS HERE
PARSERS = {
    Provider.GOOGLE: GoogleOAuthParser(),
    Provider.MICROSOFT: MicrosoftOAuthParser(),
    Provider.APPLE: AppleOAuthParser(),
}

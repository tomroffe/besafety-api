import logging

import jwt
from fastapi import APIRouter, HTTPException, Path, Query, Request
from fastapi.responses import RedirectResponse

from besafety.api.deps import SessionDep
from besafety.core.config import settings
from besafety.core.oauth import PARSERS, oauth
from besafety.core.security import create_tokens
from besafety.crud.user import (
    create_user_social,
    create_user_social_provider,
    get_social_provider,
    get_user_by_email,
)
from besafety.models import (
    User,
    UserCreateSocial,
    UserSocialProvider,
)
from besafety.schemas.oauth import AuthCallbackResponse, OAuthUserInfo, Provider

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/auth", tags=["Authentication"])


# @router.post("/refresh")
# async def refresh_token(
#     refresh_token: str = Body(..., embed=True), session: SessionDep
# ):
#     try:
#         payload = jwt.decode(refresh_token, settings.SECRET_KEY, algorithms=[ALGORITHM])
#         if payload.get("scope") != "refresh_token":
#             raise HTTPException(401, "Invalid token scope")
#
#         user_email = payload["sub"]
#         user: User | None = get_user_by_email(session=session, email=user_info.email)
#         if not user:
#             raise HTTPException(401, "User not found")
#
#         # Optional: rotate refresh token
#         new_refresh = create_refresh_token(user_email)
#
#         return {
#             "access_token": create_access_token(user_email),
#             "refresh_token": new_refresh,  # rotate!
#             "token_type": "bearer",
#             "expires_in": 900,
#         }
#     except jwt.PyJWTError:
#         raise HTTPException(401, "Invalid refresh token")
#
#


@router.get("/login/{provider}")
async def login(
    request: Request,
    provider: Provider = Path(...),
    redirect_to: str = Query("/dashboard", description="Where to go after login"),
):
    state_data = {
        "redirect_to": redirect_to,
        "provider": provider.value,
    }
    state = jwt.encode(state_data, settings.SECRET_KEY, algorithm=settings.algorithm)

    redirect_uri = str(request.url_for("social_callback", provider=provider.value))

    client = oauth.create_client(provider.value)
    return await client.authorize_redirect(
        request, redirect_uri=redirect_uri, state=state
    )


@router.get("/callback/{provider}", name="social_callback")
async def social_callback(
    request: Request,
    session: SessionDep,
    provider: Provider = Path(..., description="OAuth provider"),
):
    # 1. Get and validate state
    state = request.query_params.get("state")
    if not state:
        raise HTTPException(400, "Missing state")

    try:
        state_data = jwt.decode(
            state, settings.SECRET_KEY, algorithms=[settings.algorithm]
        )
        redirect_to = state_data.get("redirect_to", "/dashboard")
    except jwt.PyJWTError:
        raise HTTPException(400, "Invalid state")

    # 2. Rest of your logic (unchanged)
    client = oauth.create_client(provider.value)
    try:
        token = await client.authorize_access_token(request)
    except Exception as e:
        raise HTTPException(400, detail=f"OAuth failed: {e}")

    parser = PARSERS[provider]
    user_info: OAuthUserInfo = await parser.parse(client, token, request)

    user = get_user_by_email(session=session, email=user_info.email)
    if not user:
        user = create_user_social(
            session=session,
            user_create=UserCreateSocial(email=user_info.email, name=user_info.name),
            provider=provider.value,
            provider_id=user_info.sub,
        )
    else:
        social_provider = get_social_provider(
            session=session, provider_id=user_info.sub, provider=provider.value
        )
        if not social_provider:
            create_user_social_provider(
                session=session,
                user_id=user.id,
                provider=provider.value,
                provider_id=user_info.sub,
            )

    tokens = create_tokens(subject=user.email)

    callback = AuthCallbackResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        redirect_to=redirect_to,
    )
    logging.info(f"{settings.UI_AUTH_CALLBACK_URL}")
    redirect_url = callback.to_redirect_url(f"{settings.UI_AUTH_CALLBACK_URL}")

    return RedirectResponse(url=redirect_url)

"""Authentication endpoints."""

from fastapi import APIRouter, Request

from app.core.deps import CurrentUser, DbSession, client_ip
from app.core.rate_limit import rate_limit
from app.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserMe
from app.schemas.common import MessageResponse, ok
from app.services import auth_service
from app.services.activity_service import log_activity

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(payload: LoginRequest, request: Request, db: DbSession):
    await rate_limit(request, limit=20, window=60)
    user = await auth_service.authenticate_user(db, payload.email, payload.password)
    tokens = await auth_service.issue_tokens(
        db,
        user,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    await log_activity(
        db,
        user_id=user.id,
        action="login",
        resource_type="auth",
        resource_id=str(user.id),
        message="User logged in",
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ok(tokens.model_dump())


@router.post("/refresh")
async def refresh(payload: RefreshRequest, request: Request, db: DbSession):
    await rate_limit(request, limit=30, window=60)
    tokens = await auth_service.rotate_refresh_token(
        db,
        payload.refresh_token,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ok(tokens.model_dump())


@router.post("/logout", response_model=MessageResponse)
async def logout(payload: RefreshRequest, db: DbSession, user: CurrentUser):
    await auth_service.revoke_refresh_token(db, payload.refresh_token)
    return MessageResponse(message="Logged out")


@router.get("/me")
async def me(user: CurrentUser):
    return ok(auth_service.build_user_me(user).model_dump())

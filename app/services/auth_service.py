"""Authentication and token lifecycle services."""

from datetime import UTC, datetime
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.rbac import Role, RolePermission, UserRole
from app.models.user import RefreshToken, User
from app.schemas.auth import TokenResponse, UserMe


def _hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
    result = await db.execute(
        select(User)
        .where(User.email == email.lower(), User.deleted_at.is_(None))
        .options(
            selectinload(User.roles)
            .selectinload(UserRole.role)
            .selectinload(Role.permissions)
            .selectinload(RolePermission.permission)
        )
    )
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("Account is inactive")
    return user


async def issue_tokens(
    db: AsyncSession,
    user: User,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> TokenResponse:
    access = create_access_token(str(user.id), {"email": user.email})
    refresh, jti, expires_at = create_refresh_token(str(user.id))

    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti,
            token_hash=_hash_token(refresh),
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    )
    user.last_login_at = datetime.now(UTC)
    await db.flush()

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
    )


async def rotate_refresh_token(
    db: AsyncSession,
    refresh_token: str,
    *,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
    except Exception as exc:
        raise UnauthorizedError("Invalid refresh token") from exc

    if payload.get("type") != "refresh":
        raise UnauthorizedError("Invalid token type")

    jti = payload.get("jti")
    user_id = payload.get("sub")
    if not jti or not user_id:
        raise UnauthorizedError("Invalid refresh token")

    result = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    stored = result.scalar_one_or_none()
    if stored is None:
        raise UnauthorizedError("Refresh token not recognized")
    if stored.revoked_at is not None:
        # Possible reuse — revoke all tokens for this user
        all_tokens = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == stored.user_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        now = datetime.now(UTC)
        for token in all_tokens.scalars():
            token.revoked_at = now
        await db.flush()
        raise UnauthorizedError("Refresh token reuse detected")

    if stored.expires_at < datetime.now(UTC):
        raise UnauthorizedError("Refresh token expired")

    if stored.token_hash != _hash_token(refresh_token):
        raise UnauthorizedError("Refresh token mismatch")

    user_result = await db.execute(
        select(User).where(User.id == stored.user_id, User.deleted_at.is_(None))
    )
    user = user_result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or inactive")

    stored.revoked_at = datetime.now(UTC)
    new_tokens = await issue_tokens(
        db, user, ip_address=ip_address, user_agent=user_agent
    )
    # Link rotation chain
    new_payload = decode_token(new_tokens.refresh_token)
    stored.replaced_by_jti = new_payload.get("jti")
    await db.flush()
    return new_tokens


async def revoke_refresh_token(db: AsyncSession, refresh_token: str) -> None:
    try:
        payload = decode_token(refresh_token)
    except Exception:
        return
    jti = payload.get("jti")
    if not jti:
        return
    result = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    stored = result.scalar_one_or_none()
    if stored and stored.revoked_at is None:
        stored.revoked_at = datetime.now(UTC)
        await db.flush()


def build_user_me(user: User) -> UserMe:
    roles = []
    permissions: set[str] = set()
    for ur in user.roles:
        if ur.role:
            roles.append(ur.role)
            for rp in ur.role.permissions:
                if rp.permission:
                    permissions.add(rp.permission.slug)
    if user.is_superuser:
        permissions.add("*")

    return UserMe(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        avatar_url=user.avatar_url,
        last_login_at=user.last_login_at,
        roles=[{"id": r.id, "name": r.name, "slug": r.slug} for r in roles],
        permissions=sorted(permissions),
    )


def hash_user_password(password: str) -> str:
    return hash_password(password)

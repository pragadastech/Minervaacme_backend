"""Admin website settings."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.core.deps import DbSession, client_ip, require_permissions

from app.models.user import User
from app.core.exceptions import NotFoundError
from app.models.website import WebsiteSettings
from app.schemas.common import ok
from app.schemas.website import WebsiteSettingsOut, WebsiteSettingsUpdate
from app.services.activity_service import log_activity

router = APIRouter(prefix="/settings", tags=["admin-settings"])


@router.get("")
async def get_settings(
    db: DbSession,
    _: User = Depends(require_permissions("settings.manage")),
):
    result = await db.execute(select(WebsiteSettings).limit(1))
    row = result.scalar_one_or_none()
    if row is None:
        raise NotFoundError("Website settings not found")
    return ok(WebsiteSettingsOut.model_validate(row).model_dump())


@router.put("")
async def update_settings(
    payload: WebsiteSettingsUpdate,
    request: Request,
    db: DbSession,
    user: User = Depends(require_permissions("settings.manage")),
):
    result = await db.execute(select(WebsiteSettings).limit(1))
    row = result.scalar_one_or_none()
    if row is None:
        raise NotFoundError("Website settings not found")

    before = {"site_title": row.site_title}
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    await db.flush()
    await log_activity(
        db,
        user_id=user.id,
        action="update",
        resource_type="website_settings",
        resource_id=str(row.id),
        message="Updated website settings",
        before=before,
        after={"site_title": row.site_title},
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ok(WebsiteSettingsOut.model_validate(row).model_dump())

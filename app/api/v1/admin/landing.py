"""Admin landing page content."""

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from app.core.deps import DbSession, client_ip, require_permissions
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.website import WebsiteSettings
from app.schemas.common import ok
from app.services.activity_service import log_activity
from app.services.landing_config import merge_landing_config

router = APIRouter(prefix="/landing", tags=["admin-landing"])


class LandingUpdate(BaseModel):
    landing_config: dict = Field(default_factory=dict)


@router.get("")
async def get_landing(
    db: DbSession,
    _: User = Depends(require_permissions("settings.manage")),
):
    result = await db.execute(select(WebsiteSettings).limit(1))
    row = result.scalar_one_or_none()
    if row is None:
        raise NotFoundError("Website settings not found")
    return ok(merge_landing_config(row.landing_config))


@router.put("")
async def update_landing(
    payload: LandingUpdate,
    request: Request,
    db: DbSession,
    user: User = Depends(require_permissions("settings.manage")),
):
    result = await db.execute(select(WebsiteSettings).limit(1))
    row = result.scalar_one_or_none()
    if row is None:
        raise NotFoundError("Website settings not found")

    before = dict(row.landing_config or {})
    # Always merge against shared defaults so vision/mission are never dropped
    merged = merge_landing_config(payload.landing_config or {})
    row.landing_config = dict(merged)
    flag_modified(row, "landing_config")
    await db.flush()

    await log_activity(
        db,
        user_id=user.id,
        action="update",
        resource_type="landing_config",
        resource_id=str(row.id),
        message="Updated landing page content",
        before=before,
        after=merged,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ok(merged)

"""Admin landing page content."""

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.deps import DbSession, client_ip, require_permissions
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.models.website import WebsiteSettings
from app.schemas.common import ok
from app.services.activity_service import log_activity

router = APIRouter(prefix="/landing", tags=["admin-landing"])

DEFAULT_LANDING = {
    "hero": {
        "eyebrow": "",
        "headline": "",
        "subheadline": "",
        "image_url": "",
        "primary_cta_label": "View products",
        "primary_cta_href": "#products",
        "secondary_cta_label": "Meet the people",
        "secondary_cta_href": "#people",
    },
    "products": {
        "eyebrow": "Products",
        "title": "What we build",
        "subtitle": "",
    },
    "people": {
        "eyebrow": "People",
        "title": "Dedicated to people",
        "subtitle": "",
    },
    "contact": {
        "eyebrow": "",
        "title": "Get in touch",
        "content": "",
    },
    "about": {
        "eyebrow": "About us",
        "title": "Our story",
        "content": "",
        "image_url": "",
    },
}


class LandingUpdate(BaseModel):
    landing_config: dict = Field(default_factory=dict)


def _merged_landing(existing: dict | None) -> dict:
    current = existing or {}
    merged = {**DEFAULT_LANDING}
    for section, defaults in DEFAULT_LANDING.items():
        section_data = current.get(section) or {}
        merged[section] = {**defaults, **section_data}
    return merged


@router.get("")
async def get_landing(
    db: DbSession,
    _: User = Depends(require_permissions("settings.manage")),
):
    result = await db.execute(select(WebsiteSettings).limit(1))
    row = result.scalar_one_or_none()
    if row is None:
        raise NotFoundError("Website settings not found")
    return ok(_merged_landing(row.landing_config))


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
    row.landing_config = _merged_landing(payload.landing_config)
    await db.flush()
    await log_activity(
        db,
        user_id=user.id,
        action="update",
        resource_type="landing_config",
        resource_id=str(row.id),
        message="Updated landing page content",
        before=before,
        after=row.landing_config,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    return ok(row.landing_config)

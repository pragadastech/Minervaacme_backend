"""Public website settings and navigation."""

from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.deps import DbSession
from app.core.exceptions import NotFoundError
from app.models.navigation import NavigationItem, NavigationMenu
from app.models.website import WebsiteSettings
from app.schemas.common import ok
from app.schemas.website import PublicWebsiteOut
from app.services.landing_config import merge_landing_config

router = APIRouter(tags=["public-website"])


def _serialize_nav_item(item: NavigationItem) -> dict:
    return {
        "id": str(item.id),
        "label": item.label,
        "href": item.href,
        "link_type": item.link_type,
        "open_in_new_tab": item.open_in_new_tab,
        "icon": item.icon,
        "children": [
            _serialize_nav_item(child)
            for child in sorted(item.children, key=lambda c: c.display_order)
            if child.is_visible
        ],
    }


@router.get("/website")
async def get_public_website(db: DbSession):
    result = await db.execute(select(WebsiteSettings).limit(1))
    settings_row = result.scalar_one_or_none()
    if settings_row is None:
        raise NotFoundError("Website settings not configured")

    # Never expose custom_scripts to public consumers via this payload's admin fields
    data = PublicWebsiteOut(
        site_title=settings_row.site_title,
        tagline=settings_row.tagline,
        logo_url=settings_row.logo_url,
        logo_dark_url=settings_row.logo_dark_url,
        favicon_url=settings_row.favicon_url,
        theme=settings_row.theme or {},
        header_config=settings_row.header_config or {},
        footer_config=settings_row.footer_config or {},
        social_links=settings_row.social_links or {},
        contact_info=settings_row.contact_info or {},
        announcement_bar=settings_row.announcement_bar,
        default_seo=settings_row.default_seo or {},
        landing_config=merge_landing_config(settings_row.landing_config),
        maintenance_mode=settings_row.maintenance_mode,
    )
    return ok(data.model_dump())


@router.get("/navigation")
async def get_public_navigation(db: DbSession):
    result = await db.execute(
        select(NavigationMenu)
        .where(NavigationMenu.is_active.is_(True))
        .options(selectinload(NavigationMenu.items).selectinload(NavigationItem.children))
    )
    menus = result.scalars().all()
    payload = {}
    for menu in menus:
        roots = [
            item
            for item in menu.items
            if item.parent_id is None and item.is_visible
        ]
        roots.sort(key=lambda i: i.display_order)
        payload[menu.location] = {
            "id": str(menu.id),
            "name": menu.name,
            "location": menu.location,
            "items": [_serialize_nav_item(item) for item in roots],
        }
    return ok(payload)

"""Admin dashboard statistics."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.core.deps import DbSession, require_permissions
from app.models.content import ContactSubmission, Product, TeamMember
from app.models.media import MediaAsset
from app.models.user import User
from app.schemas.common import ok

router = APIRouter(prefix="/dashboard", tags=["admin-dashboard"])


@router.get("")
async def dashboard_stats(
    db: DbSession,
    _: User = Depends(require_permissions("analytics.view")),
):
    products = (
        await db.execute(
            select(func.count()).select_from(Product).where(Product.deleted_at.is_(None))
        )
    ).scalar_one()
    people = (
        await db.execute(
            select(func.count()).select_from(TeamMember).where(TeamMember.deleted_at.is_(None))
        )
    ).scalar_one()
    messages = (await db.execute(select(func.count()).select_from(ContactSubmission))).scalar_one()
    media_count = (
        await db.execute(
            select(func.count()).select_from(MediaAsset).where(MediaAsset.deleted_at.is_(None))
        )
    ).scalar_one()

    return ok(
        {
            "totals": {
                "products": products,
                "people": people,
                "messages": messages,
                "media_count": media_count,
            },
            "quick_actions": [
                {"label": "Edit landing page", "href": "/admin/landing"},
                {"label": "Add product", "href": "/admin/products"},
                {"label": "Add person", "href": "/admin/people"},
            ],
        }
    )

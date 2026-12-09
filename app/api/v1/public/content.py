"""Public product and people listings."""

from fastapi import APIRouter
from sqlalchemy import select

from app.core.deps import DbSession
from app.core.exceptions import NotFoundError
from app.models.content import Product, TeamMember
from app.schemas.common import ok

router = APIRouter(tags=["public-content"])


def _serialize_product(item: Product) -> dict:
    return {
        "id": str(item.id),
        "title": item.title,
        "slug": item.slug,
        "summary": item.summary,
        "description": item.description,
        "image_url": item.image_url,
        "product_url": item.product_url,
        "features": item.features or [],
        "gallery": item.gallery or [],
    }


@router.get("/products")
async def list_products(db: DbSession):
    result = await db.execute(
        select(Product)
        .where(Product.is_published.is_(True), Product.deleted_at.is_(None))
        .order_by(Product.display_order)
    )
    items = result.scalars().all()
    return ok([_serialize_product(i) for i in items])


@router.get("/products/{slug}")
async def get_product(slug: str, db: DbSession):
    result = await db.execute(
        select(Product).where(
            Product.slug == slug,
            Product.is_published.is_(True),
            Product.deleted_at.is_(None),
        )
    )
    item = result.scalar_one_or_none()
    if item is None:
        raise NotFoundError("Product not found")
    return ok(_serialize_product(item))


@router.get("/people")
async def list_people(db: DbSession):
    result = await db.execute(
        select(TeamMember)
        .where(TeamMember.is_published.is_(True), TeamMember.deleted_at.is_(None))
        .order_by(TeamMember.display_order, TeamMember.created_at.desc())
    )
    items = result.scalars().all()
    return ok(
        [
            {
                "id": str(i.id),
                "full_name": i.full_name,
                "relationship": i.relationship or i.role_title,
                "bio": i.bio,
                "photo_url": i.photo_url,
            }
            for i in items
        ]
    )

"""Simple admin product management."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from slugify import slugify
from sqlalchemy import func, select

from app.core.deps import DbSession, require_permissions
from app.core.exceptions import NotFoundError
from app.models.content import Product
from app.models.user import User
from app.schemas.common import MessageResponse, ok, paginated

router = APIRouter(prefix="/products", tags=["admin-products"])


class ProductIn(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    image_url: str | None = None
    product_url: str | None = None
    is_published: bool = True
    display_order: int = 0


def _serialize(row: Product) -> dict:
    return {
        "id": str(row.id),
        "title": row.title,
        "slug": row.slug,
        "description": row.description,
        "summary": row.summary,
        "image_url": row.image_url,
        "product_url": row.product_url,
        "is_published": row.is_published,
        "display_order": row.display_order,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.get("")
async def list_products(
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    stmt = select(Product).where(Product.deleted_at.is_(None))
    total = (
        await db.execute(select(func.count()).select_from(Product).where(Product.deleted_at.is_(None)))
    ).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(Product.display_order, Product.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return paginated([_serialize(r) for r in rows], total=total, page=page, page_size=page_size)


@router.post("")
async def create_product(
    payload: ProductIn,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    row = Product(
        title=payload.title,
        slug=slugify(payload.title) or "product",
        description=payload.description,
        summary=(payload.description or "")[:500] or None,
        image_url=payload.image_url,
        product_url=payload.product_url,
        is_published=payload.is_published,
        display_order=payload.display_order,
        published_at=datetime.now(UTC) if payload.is_published else None,
        features=[],
        gallery=[],
        meta={},
    )
    # Ensure unique slug
    base = row.slug
    n = 1
    while (
        await db.execute(
            select(Product).where(Product.slug == row.slug, Product.deleted_at.is_(None))
        )
    ).scalar_one_or_none():
        n += 1
        row.slug = f"{base}-{n}"
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return ok(_serialize(row))


@router.patch("/{item_id}")
async def update_product(
    item_id: UUID,
    payload: ProductIn,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    row = (
        await db.execute(select(Product).where(Product.id == item_id, Product.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Product not found")
    row.title = payload.title
    row.description = payload.description
    row.summary = (payload.description or "")[:500] or None
    row.image_url = payload.image_url
    row.product_url = payload.product_url
    row.is_published = payload.is_published
    row.display_order = payload.display_order
    if payload.is_published and not row.published_at:
        row.published_at = datetime.now(UTC)
    await db.flush()
    return ok(_serialize(row))


@router.delete("/{item_id}", response_model=MessageResponse)
async def delete_product(
    item_id: UUID,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    row = (
        await db.execute(select(Product).where(Product.id == item_id, Product.deleted_at.is_(None)))
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Product not found")
    row.deleted_at = datetime.now(UTC)
    await db.flush()
    return MessageResponse(message="Product deleted")

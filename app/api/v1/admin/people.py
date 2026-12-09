"""Simple admin people management."""

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.core.deps import DbSession, require_permissions
from app.core.exceptions import AppException, NotFoundError
from app.models.content import TeamMember
from app.models.user import User
from app.schemas.common import MessageResponse, ok, paginated

router = APIRouter(prefix="/people", tags=["admin-people"])


class PersonIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=150)
    relationship: str = Field(min_length=1, max_length=150)
    bio: str | None = None
    photo_url: str | None = None
    is_published: bool = True
    display_order: int | None = None


class PeopleReorderIn(BaseModel):
    ordered_ids: list[UUID] = Field(min_length=1)


def _serialize(row: TeamMember) -> dict:
    return {
        "id": str(row.id),
        "full_name": row.full_name,
        "relationship": row.relationship or row.role_title,
        "bio": row.bio,
        "photo_url": row.photo_url,
        "is_published": row.is_published,
        "display_order": row.display_order,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.get("")
async def list_people(
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    total = (
        await db.execute(
            select(func.count()).select_from(TeamMember).where(TeamMember.deleted_at.is_(None))
        )
    ).scalar_one()
    rows = (
        await db.execute(
            select(TeamMember)
            .where(TeamMember.deleted_at.is_(None))
            .order_by(TeamMember.display_order, TeamMember.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return paginated([_serialize(r) for r in rows], total=total, page=page, page_size=page_size)


@router.post("")
async def create_person(
    payload: PersonIn,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    display_order = payload.display_order
    if display_order is None:
        max_order = (
            await db.execute(
                select(func.max(TeamMember.display_order)).where(TeamMember.deleted_at.is_(None))
            )
        ).scalar_one()
        display_order = 0 if max_order is None else max_order + 1

    row = TeamMember(
        full_name=payload.full_name,
        role_title=payload.relationship,
        relationship=payload.relationship,
        bio=payload.bio,
        photo_url=payload.photo_url,
        is_published=payload.is_published,
        display_order=display_order,
        published_at=datetime.now(UTC) if payload.is_published else None,
        social_links={},
    )
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return ok(_serialize(row))


@router.put("/reorder")
async def reorder_people(
    payload: PeopleReorderIn,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    if len(set(payload.ordered_ids)) != len(payload.ordered_ids):
        raise AppException("Duplicate person IDs in reorder request", status_code=400, code="bad_request")

    rows = (
        await db.execute(
            select(TeamMember)
            .where(TeamMember.deleted_at.is_(None))
            .order_by(TeamMember.display_order, TeamMember.created_at.desc())
        )
    ).scalars().all()
    by_id = {row.id: row for row in rows}

    ordered_rows: list[TeamMember] = []
    for item_id in payload.ordered_ids:
        row = by_id.get(item_id)
        if row is None:
            raise NotFoundError("Person not found")
        ordered_rows.append(row)

    seen_ids = set(payload.ordered_ids)
    for row in rows:
        if row.id not in seen_ids:
            ordered_rows.append(row)

    for index, row in enumerate(ordered_rows):
        row.display_order = index

    await db.flush()
    return ok([_serialize(r) for r in ordered_rows])


@router.patch("/{item_id}")
async def update_person(
    item_id: UUID,
    payload: PersonIn,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    row = (
        await db.execute(
            select(TeamMember).where(TeamMember.id == item_id, TeamMember.deleted_at.is_(None))
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Person not found")
    row.full_name = payload.full_name
    row.role_title = payload.relationship
    row.relationship = payload.relationship
    row.bio = payload.bio
    row.photo_url = payload.photo_url
    row.is_published = payload.is_published
    if payload.display_order is not None:
        row.display_order = payload.display_order
    if payload.is_published and not row.published_at:
        row.published_at = datetime.now(UTC)
    await db.flush()
    return ok(_serialize(row))


@router.delete("/{item_id}", response_model=MessageResponse)
async def delete_person(
    item_id: UUID,
    db: DbSession,
    _: User = Depends(require_permissions("content.manage")),
):
    row = (
        await db.execute(
            select(TeamMember).where(TeamMember.id == item_id, TeamMember.deleted_at.is_(None))
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Person not found")
    row.deleted_at = datetime.now(UTC)
    await db.flush()
    return MessageResponse(message="Person deleted")

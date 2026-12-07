"""Admin contact submission management."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.core.deps import DbSession, require_permissions
from app.core.exceptions import NotFoundError
from app.models.content import ContactSubmission
from app.models.user import User
from app.schemas.common import ok, paginated

router = APIRouter(tags=["admin-contacts"])


class ContactStatusUpdate(BaseModel):
    status: str
    internal_notes: str | None = None


@router.get("/contacts")
async def list_contacts(
    db: DbSession,
    _: User = Depends(require_permissions("contacts.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    search: str | None = None,
):
    stmt = select(ContactSubmission)
    count_stmt = select(func.count()).select_from(ContactSubmission)
    if status:
        stmt = stmt.where(ContactSubmission.status == status)
        count_stmt = count_stmt.where(ContactSubmission.status == status)
    if search:
        like = f"%{search}%"
        stmt = stmt.where(
            ContactSubmission.email.ilike(like) | ContactSubmission.name.ilike(like)
        )
        count_stmt = count_stmt.where(
            ContactSubmission.email.ilike(like) | ContactSubmission.name.ilike(like)
        )
    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            stmt.order_by(ContactSubmission.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()
    return paginated(
        [
            {
                "id": str(r.id),
                "name": r.name,
                "email": r.email,
                "phone": r.phone,
                "subject": r.subject,
                "message": r.message,
                "status": r.status,
                "internal_notes": r.internal_notes,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/contacts/{item_id}")
async def update_contact(
    item_id: UUID,
    payload: ContactStatusUpdate,
    db: DbSession,
    _: User = Depends(require_permissions("contacts.manage")),
):
    row = (
        await db.execute(select(ContactSubmission).where(ContactSubmission.id == item_id))
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Contact submission not found")
    row.status = payload.status
    if payload.internal_notes is not None:
        row.internal_notes = payload.internal_notes
    await db.flush()
    return ok({"id": str(row.id), "status": row.status})

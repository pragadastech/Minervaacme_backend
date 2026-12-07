"""Admin media library endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.core.deps import DbSession, require_permissions

from app.models.user import User
from app.schemas.common import MessageResponse, ok, paginated
from app.services import media_service

router = APIRouter(prefix="/media", tags=["admin-media"])


@router.get("")
async def list_media(
    db: DbSession,
    _: User = Depends(require_permissions("media.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    search: str | None = None,
    media_type: str | None = None,
    category: str | None = None,
):
    items, total = await media_service.list_media(
        db,
        page=page,
        page_size=page_size,
        search=search,
        media_type=media_type,
        category=category,
    )
    return paginated(
        [
            {
                "id": str(i.id),
                "filename": i.filename,
                "original_filename": i.original_filename,
                "url": i.url,
                "mime_type": i.mime_type,
                "file_size": i.file_size,
                "width": i.width,
                "height": i.height,
                "alt_text": i.alt_text,
                "category": i.category,
                "media_type": i.media_type,
                "usage_count": i.usage_count,
                "created_at": i.created_at.isoformat(),
            }
            for i in items
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/upload")
async def upload_media(
    db: DbSession,
    user: User = Depends(require_permissions("media.manage")),
    file: UploadFile = File(...),
    alt_text: str | None = Form(default=None),
    category: str | None = Form(default=None),
):
    asset = await media_service.upload_media(
        db, file, user_id=user.id, alt_text=alt_text, category=category
    )
    return ok(
        {
            "id": str(asset.id),
            "url": asset.url,
            "original_filename": asset.original_filename,
            "mime_type": asset.mime_type,
            "file_size": asset.file_size,
            "width": asset.width,
            "height": asset.height,
            "media_type": asset.media_type,
            "alt_text": asset.alt_text,
        }
    )


@router.patch("/{media_id}")
async def update_media(
    media_id: UUID,
    db: DbSession,
    _: User = Depends(require_permissions("media.manage")),
    alt_text: str | None = None,
    title: str | None = None,
    category: str | None = None,
):
    asset = await media_service.get_media_or_404(db, media_id)
    if alt_text is not None:
        asset.alt_text = alt_text
    if title is not None:
        asset.title = title
    if category is not None:
        asset.category = category
    await db.flush()
    return ok(
        {
            "id": str(asset.id),
            "alt_text": asset.alt_text,
            "title": asset.title,
            "category": asset.category,
            "url": asset.url,
        }
    )


@router.delete("/{media_id}", response_model=MessageResponse)
async def delete_media(
    media_id: UUID,
    db: DbSession,
    _: User = Depends(require_permissions("media.manage")),
):
    asset = await media_service.get_media_or_404(db, media_id)
    await media_service.soft_delete_media(db, asset)
    return MessageResponse(message="Media deleted")

"""Media upload and registry services."""

import hashlib
import mimetypes
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppException, NotFoundError
from app.models.media import MediaAsset
from app.services.storage.local import LocalStorage
from app.services.storage.s3 import S3Storage

ALLOWED_MIME_PREFIXES = ("image/", "video/", "application/pdf", "application/msword")
ALLOWED_MIME_EXACT = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


def get_storage():
    if settings.storage_backend == "s3":
        return S3Storage()
    return LocalStorage()


def _media_type_from_mime(mime: str) -> str:
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("video/"):
        return "video"
    if mime in ALLOWED_MIME_EXACT or mime.startswith("application/"):
        return "document"
    return "other"


def _validate_mime(mime: str) -> None:
    if mime in ALLOWED_MIME_EXACT:
        return
    if any(mime.startswith(prefix) for prefix in ("image/", "video/")):
        return
    raise AppException("File type not allowed", status_code=400, code="invalid_file_type")


async def upload_media(
    db: AsyncSession,
    file: UploadFile,
    *,
    user_id: UUID | None,
    alt_text: str | None = None,
    category: str | None = None,
) -> MediaAsset:
    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise AppException(
            f"File exceeds maximum size of {settings.max_upload_size_mb}MB",
            status_code=400,
            code="file_too_large",
        )

    mime = file.content_type or mimetypes.guess_type(file.filename or "")[0] or "application/octet-stream"
    _validate_mime(mime)

    ext = Path(file.filename or "file").suffix.lower() or mimetypes.guess_extension(mime) or ""
    key = f"{datetime.now(UTC).strftime('%Y/%m/%d')}/{uuid4().hex}{ext}"
    storage = get_storage()
    url = await storage.save(key=key, fileobj=BytesIO(content), content_type=mime)

    width = height = None
    if mime.startswith("image/"):
        try:
            from PIL import Image

            with Image.open(BytesIO(content)) as img:
                width, height = img.size
        except Exception:
            pass

    asset = MediaAsset(
        filename=Path(key).name,
        original_filename=file.filename or Path(key).name,
        url=url,
        storage_key=key,
        mime_type=mime,
        file_size=len(content),
        width=width,
        height=height,
        alt_text=alt_text,
        category=category,
        media_type=_media_type_from_mime(mime),
        checksum=hashlib.sha256(content).hexdigest(),
        uploaded_by_id=user_id,
        meta={},
    )
    db.add(asset)
    await db.flush()
    await db.refresh(asset)
    return asset


async def list_media(
    db: AsyncSession,
    *,
    page: int = 1,
    page_size: int = 24,
    search: str | None = None,
    media_type: str | None = None,
    category: str | None = None,
) -> tuple[list[MediaAsset], int]:
    stmt = select(MediaAsset).where(MediaAsset.deleted_at.is_(None))
    count_stmt = select(func.count()).select_from(MediaAsset).where(MediaAsset.deleted_at.is_(None))
    if search:
        like = f"%{search}%"
        stmt = stmt.where(
            MediaAsset.original_filename.ilike(like) | MediaAsset.alt_text.ilike(like)
        )
        count_stmt = count_stmt.where(
            MediaAsset.original_filename.ilike(like) | MediaAsset.alt_text.ilike(like)
        )
    if media_type:
        stmt = stmt.where(MediaAsset.media_type == media_type)
        count_stmt = count_stmt.where(MediaAsset.media_type == media_type)
    if category:
        stmt = stmt.where(MediaAsset.category == category)
        count_stmt = count_stmt.where(MediaAsset.category == category)

    total = (await db.execute(count_stmt)).scalar_one()
    result = await db.execute(
        stmt.order_by(MediaAsset.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(result.scalars().all()), total


async def get_media_or_404(db: AsyncSession, media_id: UUID) -> MediaAsset:
    result = await db.execute(
        select(MediaAsset).where(MediaAsset.id == media_id, MediaAsset.deleted_at.is_(None))
    )
    asset = result.scalar_one_or_none()
    if asset is None:
        raise NotFoundError("Media not found")
    return asset


async def soft_delete_media(db: AsyncSession, asset: MediaAsset) -> None:
    asset.deleted_at = datetime.now(UTC)
    try:
        await get_storage().delete(key=asset.storage_key)
    except Exception:
        pass
    await db.flush()

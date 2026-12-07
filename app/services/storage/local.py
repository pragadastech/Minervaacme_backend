"""Local filesystem storage backend."""

from pathlib import Path
from typing import BinaryIO

import aiofiles

from app.core.config import settings
from app.services.storage.base import StorageBackend


class LocalStorage(StorageBackend):
    def __init__(self) -> None:
        self.root = Path(settings.media_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    async def save(self, *, key: str, fileobj: BinaryIO, content_type: str) -> str:
        dest = self.root / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = fileobj.read()
        async with aiofiles.open(dest, "wb") as f:
            await f.write(data)
        return f"{settings.media_url.rstrip('/')}/{key}"

    async def delete(self, *, key: str) -> None:
        path = self.root / key
        if path.exists():
            path.unlink()

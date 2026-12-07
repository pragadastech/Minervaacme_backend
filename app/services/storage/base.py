"""Storage backend protocol."""

from abc import ABC, abstractmethod
from typing import BinaryIO


class StorageBackend(ABC):
    @abstractmethod
    async def save(self, *, key: str, fileobj: BinaryIO, content_type: str) -> str:
        """Persist file and return public URL."""

    @abstractmethod
    async def delete(self, *, key: str) -> None:
        """Delete file by storage key."""

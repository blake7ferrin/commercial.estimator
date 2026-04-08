import os
import uuid
from pathlib import Path

from app.config import settings


class LocalStorageService:
    """Local filesystem storage; swap for S3-compatible backend later."""

    def __init__(self, base_path: str | None = None) -> None:
        self.base = Path(base_path or settings.storage_path)
        self.base.mkdir(parents=True, exist_ok=True)

    def _full_path(self, key: str) -> Path:
        path = self.base / key
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def save_bytes(self, data: bytes, suffix: str = "") -> str:
        key = f"{uuid.uuid4().hex}{suffix}"
        path = self._full_path(key)
        path.write_bytes(data)
        return key

    def read_bytes(self, key: str) -> bytes:
        p = self.base / key
        if not p.is_file():
            raise FileNotFoundError(key)
        return p.read_bytes()

    def open_path(self, key: str) -> str:
        """Absolute path for libraries that need a filesystem path."""
        p = self.base / key
        if not p.is_file():
            raise FileNotFoundError(key)
        return os.fspath(p.resolve())


def get_storage() -> LocalStorageService:
    return LocalStorageService()

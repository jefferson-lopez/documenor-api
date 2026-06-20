from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings
from app.storage.base import FileStorage


class LocalFileStorage(FileStorage):
    def save_encrypted_file(self, user_id: str, document_id: str, filename: str, content: bytes) -> str:
        settings = get_settings()
        user_dir = settings.storage_dir / user_id
        user_dir.mkdir(parents=True, exist_ok=True)
        safe_name = Path(filename).name or "document.pdf"
        path = user_dir / f"{document_id}-{safe_name}.enc"
        path.write_bytes(content)
        return str(path)

    def read_encrypted_file(self, file_url: str) -> bytes:
        return Path(file_url).read_bytes()

    def delete_file(self, file_url: str | None) -> None:
        if not file_url:
            return
        path = Path(file_url)
        if path.exists():
            path.unlink()

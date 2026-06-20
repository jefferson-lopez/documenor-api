from __future__ import annotations

from functools import cached_property
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from app.core.config import get_settings
from app.storage.base import FileStorage


class SupabaseStorage(FileStorage):
    """Supabase Storage adapter for already-encrypted document bytes.

    The API encrypts before calling storage, so Supabase only receives opaque
    ciphertext. Use the service-role key on the server only; never expose it to
    mobile or browser clients.
    """

    @cached_property
    def client(self):  # type: ignore[no-untyped-def]
        try:
            from supabase import create_client
        except ImportError as exc:  # pragma: no cover - deployment guard
            raise RuntimeError("Install supabase dependency to use Supabase storage") from exc

        settings = get_settings()
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for Supabase storage")
        return create_client(settings.supabase_url, settings.supabase_service_role_key)

    def _object_path(self, user_id: str, document_id: str, filename: str) -> str:
        settings = get_settings()
        safe_name = Path(filename).name or "document.pdf"
        prefix = settings.supabase_storage_prefix.strip("/")
        path = f"{user_id}/{document_id}/{safe_name}.enc"
        return f"{prefix}/{path}" if prefix else path

    def _file_url(self, object_path: str) -> str:
        settings = get_settings()
        return f"supabase://{settings.supabase_storage_bucket}/{quote(object_path)}"

    def _parse_file_url(self, file_url: str) -> tuple[str, str]:
        parsed = urlparse(file_url)
        if parsed.scheme != "supabase" or not parsed.netloc:
            raise ValueError("Invalid Supabase storage URL")
        return parsed.netloc, unquote(parsed.path.lstrip("/"))

    def save_encrypted_file(self, user_id: str, document_id: str, filename: str, content: bytes) -> str:
        settings = get_settings()
        bucket = settings.supabase_storage_bucket
        object_path = self._object_path(user_id, document_id, filename)
        self.client.storage.from_(bucket).upload(
            path=object_path,
            file=content,
            file_options={
                "content-type": "application/octet-stream",
                "cache-control": "3600",
                "upsert": "false",
            },
        )
        return self._file_url(object_path)

    def read_encrypted_file(self, file_url: str) -> bytes:
        bucket, object_path = self._parse_file_url(file_url)
        content = self.client.storage.from_(bucket).download(object_path)
        if isinstance(content, bytes):
            return content
        if hasattr(content, "content"):
            return bytes(content.content)
        return bytes(content)

    def delete_file(self, file_url: str | None) -> None:
        if not file_url:
            return
        bucket, object_path = self._parse_file_url(file_url)
        self.client.storage.from_(bucket).remove([object_path])

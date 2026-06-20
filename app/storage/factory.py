from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.storage.base import FileStorage
from app.storage.local import LocalFileStorage
from app.storage.supabase import SupabaseStorage


@lru_cache
def get_file_storage() -> FileStorage:
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalFileStorage()
    if settings.storage_backend == "supabase":
        return SupabaseStorage()
    raise ValueError(f"Unsupported STORAGE_BACKEND: {settings.storage_backend}")

from __future__ import annotations

import base64
import os
from functools import lru_cache
from pathlib import Path

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except Exception:  # pragma: no cover - dependency guard for editor import
    BaseSettings = object  # type: ignore
    SettingsConfigDict = dict  # type: ignore


class Settings(BaseSettings):
    app_name: str = "Documenor API"
    api_prefix: str = ""
    database_url: str = "sqlite:///./data/documenor.db"
    jwt_secret_key: str = "dev-change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 30
    master_key: str = ""
    storage_dir: Path = Path("data/files")
    storage_backend: str = "local"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "documents"
    supabase_storage_prefix: str = "encrypted-documents"
    cors_origins: str = "*"
    embedding_dimensions: int = 1536
    auto_create_sqlite_tables: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    def master_key_bytes(self) -> bytes:
        """Return a 32-byte key suitable for AES-256-GCM.

        In production MASTER_KEY must be a base64-encoded 32-byte random key.
        For local development we derive a deterministic dev key only to keep the
        API runnable. DO NOT use the fallback in production.
        """
        if self.master_key:
            try:
                raw = base64.urlsafe_b64decode(self.master_key)
            except Exception as exc:
                raise ValueError("MASTER_KEY must be base64-url-safe encoded") from exc
            if len(raw) != 32:
                raise ValueError("MASTER_KEY must decode to exactly 32 bytes")
            return raw
        return b"documenor-dev-master-key-32bytes"[:32]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()  # type: ignore[call-arg]
    # Supabase and many hosts expose PostgreSQL URLs as `postgresql://...`.
    # SQLAlchemy maps that default URL to psycopg2. This project uses psycopg 3,
    # so normalize the URL unless the driver is already explicit.
    if settings.database_url.startswith("postgresql://"):
        settings.database_url = settings.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return settings


def ensure_runtime_dirs() -> None:
    settings = get_settings()
    if settings.storage_backend == "local":
        settings.storage_dir.mkdir(parents=True, exist_ok=True)
    if settings.database_url.startswith("sqlite"):
        Path("data").mkdir(exist_ok=True)

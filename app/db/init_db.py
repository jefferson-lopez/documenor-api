from __future__ import annotations

from app.core.config import ensure_runtime_dirs, get_settings
from app.db.session import Base, engine
from app.models import entities  # noqa: F401 - registers SQLAlchemy models


def init_db() -> None:
    """Initialize only lightweight local runtime resources.

    Production PostgreSQL schema changes belong to Alembic migrations.
    SQLite auto-create is kept for local MVP smoke testing.
    """
    settings = get_settings()
    ensure_runtime_dirs()
    if settings.database_url.startswith("sqlite") and settings.auto_create_sqlite_tables:
        Base.metadata.create_all(bind=engine)

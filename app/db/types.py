from __future__ import annotations

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy.types import JSON, TypeDecorator

from app.core.config import get_settings


class EmbeddingVector(TypeDecorator[list[float]]):
    """Portable embedding type.

    PostgreSQL uses pgvector's native `vector` type. SQLite keeps JSON so local
    smoke tests and development do not require a database server.
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):  # type: ignore[no-untyped-def]
        if dialect.name == "postgresql":
            dimensions = get_settings().embedding_dimensions
            return dialect.type_descriptor(Vector(dimensions))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: list[float] | None, dialect) -> list[float] | None:  # type: ignore[no-untyped-def]
        if value is None:
            return None
        return [float(item) for item in value]

    def process_result_value(self, value: Any, dialect) -> list[float] | None:  # type: ignore[no-untyped-def]
        if value is None:
            return None
        return [float(item) for item in value]

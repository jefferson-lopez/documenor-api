from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Tag, User
from app.schemas.categories import CategoryCreate, CategoryRead

router = APIRouter(prefix="/categories", tags=["categories"])

DEFAULT_CATEGORIES = [
    "Vehículo",
    "Salud",
    "Migración",
    "Trabajo",
    "Impuestos",
    "Banco",
    "Casa",
    "Garantías",
    "Educación",
    "Otros",
]


@router.get("", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[CategoryRead]:
    custom = list(db.scalars(select(Tag.name).where(Tag.user_id == user.id).order_by(Tag.name)))
    names = list(dict.fromkeys(DEFAULT_CATEGORIES + custom))
    return [CategoryRead(name=name) for name in names]


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> CategoryRead:
    # Categories are intentionally stored as user-scoped tags in this MVP.
    name = payload.name.strip()
    existing = db.scalar(select(Tag).where(Tag.user_id == user.id, Tag.name == name))
    if existing is None:
        db.add(Tag(user_id=user.id, name=name))
        db.commit()
    return CategoryRead(name=name)

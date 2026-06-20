from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.documents import DocumentRead, SearchResult, VectorSearchRequest
from app.services.documents import list_documents, serialize_document, vector_search

router = APIRouter(tags=["search"])


@router.post("/search/vector", response_model=dict[str, list[SearchResult]])
def search_vector(payload: VectorSearchRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict[str, list[SearchResult]]:
    return {"results": vector_search(db, user.id, payload.embedding, payload.limit)}


@router.get("/search", response_model=list[DocumentRead])
def search_text(
    q: str = Query(min_length=1),
    category: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[DocumentRead]:
    docs = list_documents(db, user.id, category=category, q=q, limit=limit, offset=offset)
    return [serialize_document(db, doc) for doc in docs]

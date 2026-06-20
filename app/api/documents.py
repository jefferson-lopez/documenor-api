from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.documents import ChunksCreate, DocumentCreate, DocumentRead, DocumentTextRead, DocumentUpdate
from app.services.documents import (
    create_document,
    delete_document,
    get_document_for_user,
    list_documents,
    read_document_file,
    read_document_text,
    replace_chunks,
    serialize_document,
    update_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
def create(payload: DocumentCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DocumentRead:
    doc = create_document(db, user.id, payload)
    return serialize_document(db, doc)


@router.get("", response_model=list[DocumentRead])
def list_user_documents(
    category: str | None = None,
    tag: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    importance_level: str | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[DocumentRead]:
    docs = list_documents(db, user.id, category, tag, date_from, date_to, importance_level, q, limit, offset)
    return [serialize_document(db, doc) for doc in docs]


@router.get("/{document_id}", response_model=DocumentRead)
def get_one(document_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DocumentRead:
    doc = get_document_for_user(db, user.id, document_id)
    return serialize_document(db, doc)


@router.patch("/{document_id}", response_model=DocumentRead)
def patch(document_id: str, payload: DocumentUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DocumentRead:
    doc = get_document_for_user(db, user.id, document_id)
    doc = update_document(db, doc, payload)
    return serialize_document(db, doc)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(document_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    doc = get_document_for_user(db, user.id, document_id)
    delete_document(db, doc)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{document_id}/file")
def file(document_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    doc = get_document_for_user(db, user.id, document_id)
    content = read_document_file(db, doc)
    media_type = doc.mime_type or "application/pdf"
    headers = {"Content-Disposition": f'attachment; filename="{doc.file_name or "document.pdf"}"'}
    return Response(content=content, media_type=media_type, headers=headers)


@router.get("/{document_id}/text", response_model=DocumentTextRead)
def text(document_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DocumentTextRead:
    doc = get_document_for_user(db, user.id, document_id)
    return DocumentTextRead(document_id=doc.id, ocr_text=read_document_text(db, doc))


@router.post("/{document_id}/chunks")
def chunks(document_id: str, payload: ChunksCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict[str, int | str]:
    doc = get_document_for_user(db, user.id, document_id)
    count = replace_chunks(db, user.id, doc, payload.chunks)
    return {"document_id": doc.id, "chunks_saved": count}

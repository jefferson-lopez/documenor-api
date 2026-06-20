from __future__ import annotations

import base64
import math
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import Float, delete, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.crypto import decrypt_bytes, decrypt_text, encrypt_bytes, encrypt_text, get_user_document_key
from app.models.entities import Document, DocumentChunk, DocumentText, Tag
from app.schemas.documents import ChunkInput, DocumentCreate, DocumentRead, DocumentUpdate, SearchResult
from app.storage.factory import get_file_storage



def validate_embedding_dimensions(embedding: list[float]) -> None:
    dimensions = get_settings().embedding_dimensions
    if dimensions is not None and len(embedding) != dimensions:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Embedding must have exactly {dimensions} dimensions",
        )

def _normalize_tag(name: str) -> str:
    return " ".join(name.strip().split())


def get_or_create_tags(db: Session, user_id: str, names: list[str]) -> list[Tag]:
    tags: list[Tag] = []
    for raw in names:
        name = _normalize_tag(raw)
        if not name:
            continue
        tag = db.scalar(select(Tag).where(Tag.user_id == user_id, Tag.name == name))
        if tag is None:
            tag = Tag(user_id=user_id, name=name)
            db.add(tag)
            db.flush()
        tags.append(tag)
    return tags


def serialize_document(db: Session, doc: Document) -> DocumentRead:
    key = get_user_document_key(db, doc.user_id)
    return DocumentRead(
        id=doc.id,
        title=decrypt_text(key, doc.title),
        description=decrypt_text(key, doc.description),
        summary=decrypt_text(key, doc.summary),
        category=doc.category,
        importance_level=doc.importance_level,
        document_date=doc.document_date,
        issuer=decrypt_text(key, doc.issuer),
        amount=doc.amount,
        file_name=doc.file_name,
        mime_type=doc.mime_type,
        file_size=doc.file_size,
        status=doc.status,
        tags=[tag.name for tag in doc.tags],
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def create_document(db: Session, user_id: str, payload: DocumentCreate) -> Document:
    key = get_user_document_key(db, user_id)
    doc = Document(
        user_id=user_id,
        title=encrypt_text(key, payload.title),
        description=encrypt_text(key, payload.description),
        summary=encrypt_text(key, payload.summary),
        category=payload.category,
        importance_level=payload.importance_level,
        document_date=payload.document_date,
        issuer=encrypt_text(key, payload.issuer),
        amount=payload.amount,
        file_name=payload.file_name,
        mime_type=payload.mime_type,
        status="active",
    )
    doc.tags = get_or_create_tags(db, user_id, payload.tags)
    db.add(doc)
    db.flush()

    if payload.file_base64:
        raw = base64.b64decode(payload.file_base64)
        encrypted = encrypt_bytes(key, raw)
        doc.file_size = len(raw)
        doc.file_url = get_file_storage().save_encrypted_file(user_id, doc.id, payload.file_name or "document.pdf", encrypted)

    if payload.ocr_text:
        db.add(DocumentText(document_id=doc.id, user_id=user_id, ocr_text=encrypt_text(key, payload.ocr_text) or b""))

    add_chunks(db, user_id, doc, payload.chunks)
    db.commit()
    db.refresh(doc)
    return doc


def get_document_for_user(db: Session, user_id: str, document_id: str) -> Document:
    doc = db.scalar(
        select(Document)
        .options(selectinload(Document.tags), selectinload(Document.text), selectinload(Document.chunks))
        .where(Document.id == document_id, Document.user_id == user_id)
    )
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return doc


def list_documents(
    db: Session,
    user_id: str,
    category: str | None = None,
    tag: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    importance_level: str | None = None,
    q: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Document]:
    stmt = select(Document).options(selectinload(Document.tags)).where(Document.user_id == user_id)
    if category:
        stmt = stmt.where(Document.category == category)
    if importance_level:
        stmt = stmt.where(Document.importance_level == importance_level)
    if date_from:
        stmt = stmt.where(Document.document_date >= date_from)
    if date_to:
        stmt = stmt.where(Document.document_date <= date_to)
    if tag:
        stmt = stmt.join(Document.tags).where(Tag.name == tag, Tag.user_id == user_id)
    if q:
        # Intentional limitation: sensitive fields are encrypted, so normal search
        # only works on non-sensitive clear fields and tags.
        like = f"%{q}%"
        stmt = stmt.outerjoin(Document.tags).where(or_(Document.category.ilike(like), Tag.name.ilike(like)))
    return list(db.scalars(stmt.order_by(Document.created_at.desc()).limit(limit).offset(offset)).unique())


def update_document(db: Session, doc: Document, payload: DocumentUpdate) -> Document:
    key = get_user_document_key(db, doc.user_id)
    values = payload.model_dump(exclude_unset=True)
    if "title" in values:
        doc.title = encrypt_text(key, values["title"])
    if "description" in values:
        doc.description = encrypt_text(key, values["description"])
    if "summary" in values:
        doc.summary = encrypt_text(key, values["summary"])
    if "category" in values:
        doc.category = values["category"]
    if "importance_level" in values:
        doc.importance_level = values["importance_level"]
    if "document_date" in values:
        doc.document_date = values["document_date"]
    if "tags" in values and values["tags"] is not None:
        doc.tags = get_or_create_tags(db, doc.user_id, values["tags"])
    db.commit()
    db.refresh(doc)
    return doc


def delete_document(db: Session, doc: Document) -> None:
    file_url = doc.file_url
    db.delete(doc)
    db.commit()
    get_file_storage().delete_file(file_url)


def read_document_file(db: Session, doc: Document) -> bytes:
    if not doc.file_url:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document has no file")
    key = get_user_document_key(db, doc.user_id)
    return decrypt_bytes(key, get_file_storage().read_encrypted_file(doc.file_url))


def read_document_text(db: Session, doc: Document) -> str:
    if doc.text is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document has no OCR text")
    key = get_user_document_key(db, doc.user_id)
    return decrypt_text(key, doc.text.ocr_text) or ""


def add_chunks(db: Session, user_id: str, doc: Document, chunks: list[ChunkInput]) -> None:
    if not chunks:
        return
    key = get_user_document_key(db, user_id)
    for chunk in chunks:
        validate_embedding_dimensions(chunk.embedding)
        db.add(
            DocumentChunk(
                document_id=doc.id,
                user_id=user_id,
                content=encrypt_text(key, chunk.content) or b"",
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                embedding=chunk.embedding,
            )
        )


def replace_chunks(db: Session, user_id: str, doc: Document, chunks: list[ChunkInput]) -> int:
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == doc.id, DocumentChunk.user_id == user_id))
    add_chunks(db, user_id, doc, chunks)
    db.commit()
    return len(chunks)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        return -1.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return -1.0
    return dot / (norm_a * norm_b)


def vector_search(db: Session, user_id: str, embedding: list[float], limit: int) -> list[SearchResult]:
    validate_embedding_dimensions(embedding)
    key = get_user_document_key(db, user_id)

    if db.bind is not None and db.bind.dialect.name == "postgresql":
        distance = DocumentChunk.embedding.op("<=>", return_type=Float)(embedding).label("distance")
        rows = db.execute(
            select(DocumentChunk, distance)
            .options(selectinload(DocumentChunk.document).selectinload(Document.tags))
            .where(DocumentChunk.user_id == user_id)
            .order_by(distance)
            .limit(limit)
        )
        return [
            SearchResult(
                document_id=chunk.document_id,
                title=decrypt_text(key, chunk.document.title),
                score=max(0.0, 1.0 - float(distance_value)),
                chunk=decrypt_text(key, chunk.content),
            )
            for chunk, distance_value in rows
        ]

    chunks = db.scalars(
        select(DocumentChunk)
        .options(selectinload(DocumentChunk.document).selectinload(Document.tags))
        .where(DocumentChunk.user_id == user_id)
    )
    scored: list[tuple[float, DocumentChunk]] = []
    for chunk in chunks:
        score = cosine_similarity(embedding, chunk.embedding)
        if score >= 0:
            scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        SearchResult(
            document_id=chunk.document_id,
            title=decrypt_text(key, chunk.document.title),
            score=score,
            chunk=decrypt_text(key, chunk.content),
        )
        for score, chunk in scored[:limit]
    ]

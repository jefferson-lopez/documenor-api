from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field


class ChunkInput(BaseModel):
    content: str
    page_number: int | None = None
    chunk_index: int
    embedding: list[float] = Field(min_length=1)


class DocumentCreate(BaseModel):
    title: str
    description: str | None = None
    summary: str | None = None
    category: str | None = None
    importance_level: str | None = None
    document_date: date | None = None
    issuer: str | None = None
    amount: float | None = None
    file_name: str | None = None
    mime_type: str | None = "application/pdf"
    file_base64: str | None = None
    ocr_text: str | None = None
    tags: list[str] = Field(default_factory=list)
    chunks: list[ChunkInput] = Field(default_factory=list)


class DocumentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    summary: str | None = None
    category: str | None = None
    importance_level: str | None = None
    document_date: date | None = None
    tags: list[str] | None = None


class DocumentRead(BaseModel):
    id: str
    title: str | None
    description: str | None
    summary: str | None
    category: str | None
    importance_level: str | None
    document_date: date | None
    issuer: str | None
    amount: float | None
    file_name: str | None
    mime_type: str | None
    file_size: int | None
    status: str
    tags: list[str]
    created_at: datetime
    updated_at: datetime


class DocumentTextRead(BaseModel):
    document_id: str
    ocr_text: str


class ChunksCreate(BaseModel):
    chunks: list[ChunkInput]


class VectorSearchRequest(BaseModel):
    embedding: list[float] = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=50)


class SearchResult(BaseModel):
    document_id: str
    title: str | None
    score: float
    chunk: str | None = None

"""Pydantic request and response schemas for document ingestion and RAG queries."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.model.chat import TokenUsage


class DocumentCreateRequest(BaseModel):
    source_url: str = Field(
        default=settings.INGEST_SOURCE_URL,
        min_length=1,
        description="The URL of the document/page to ingest",
    )
    language: str = Field(
        default=settings.INGEST_LANGUAGE or "en",
        min_length=2,
        max_length=16,
        description="Target language of the page to ingest (e.g., en, hi)",
    )
    equipment_id: str | None = Field(
        default=None,
        description="Optional equipment/product identifier associated with the document",
    )


class DocumentResponse(BaseModel):
    # model config is allowing orm object to be converted to pydantic model, which if doc.id, doc.tenant_id to id and tenant_id
    model_config = ConfigDict(from_attributes=True)
    id: str
    tenant_id: str
    source_url: str
    language: str
    equipment_id: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class IngestResponse(BaseModel):
    document_id: str = Field(..., description="ID of document to be ingested")
    tenant_id: str = Field(..., description="ID of tenant")
    source_url: str = Field(..., description="Source URL")
    language: str = Field(..., description="Language")
    status: str = Field(..., description="Status")
    chunk_count: int = Field(..., description="Number of chunks")
    embedding_dimensions: int = Field(..., description="Embedding dimensions")


class RagQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="User question to search against indexed chunks")
    top_k: int = Field(default=5, ge=1, le=20, description="Number of chunks to retrieve")
    equipment_id: str | None = Field(
        default=None,
        description="Optional equipment filter scoped within the authenticated tenant",
    )
    mode: Literal["vector", "hybrid", "hybrid_rerank"] = Field(
        default="vector",
        description="Retrieval strategy: vector-only, hybrid (vector + FTS + RRF), or hybrid + rerank",
    )
    reranker: Literal["gemini", "local"] = Field(
        default="gemini",
        description="Reranker backend when mode='hybrid_rerank' ('gemini' or 'local' CrossEncoder)",
    )


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    chunk_index: int
    source_url: str
    section: str | None = None
    language: str
    equipment_id: str | None = None
    content: str
    cosine_distance: float | None = Field(
        default=None,
        ge=0,
        le=2,
        description="Between 0 and 2 (0 = identical, 1 = unrelated, 2 = opposite)",
    )
    cosine_similarity: float | None = Field(
        default=None,
        ge=-1,
        le=1,
        description="Between -1 and 1 (1 = identical, 0 = unrelated, -1 = opposite)",
    )
    euclidean_distance: float | None = Field(
        default=None,
        ge=0,
        description="L2 / Euclidean straight-line distance (0 = identical; smaller = closer)",
    )
    fts_score: float | None = Field(
        default=None,
        ge=0,
        description="PostgreSQL full-text search ts_rank_cd score (higher = better) similar family to BM25",
    )
    rrf_score: float | None = Field(
        default=None,
        ge=0,
        description="Reciprocal Rank Fusion combined score (higher = better)",
    )
    rerank_score: float | None = Field(
        default=None,
        description="Cross-encoder reranker relevance score (higher = better)",
    )


class RagQueryResponse(BaseModel):
    tenant_id: str
    query: str
    results: list[RetrievedChunk] = Field(default_factory=list)


class Citation(BaseModel):
    chunk_id: str
    source_url: str
    section: str | None = None


class RagLLMResponse(BaseModel):
    request_id: str
    tenant_id: str
    query: str
    answer: str
    abstained: bool = False
    citations: list[Citation] = Field(default_factory=list)
    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)
    latency_ms: float = 0.0
    usage: TokenUsage | None = None

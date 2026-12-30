"""FastAPI routes for tenant-scoped document registration, ingestion, and RAG retrieval."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.llm.gemini_adapter import GeminiAdapter, LLMProviderError, LLMTimeoutError
from app.model.rag import (
    DocumentCreateRequest,
    DocumentResponse,
    IngestResponse,
    RagLLMResponse,
    RagQueryRequest,
    RagQueryResponse,
)
from app.persistence.db import get_db
from app.rag.service import (
    DocumentNotFoundError,
    answer_query,
    ingest_document,
    list_documents,
    query_chunks,
    query_chunks_hybrid,
    query_chunks_hybrid_rerank,
    register_document,  
)

router = APIRouter(tags=["rag"])


def get_tenant_id(
    x_tenant_id: str = Header(..., alias="X-Tenant-ID", min_length=1),
) -> str:
    """Extract authenticated tenant ID from the X-Tenant-ID header.

    TODO:
    1. Strip whitespace from `x_tenant_id`.
    2. If empty, raise `HTTPException(status_code=400, detail="X-Tenant-ID header is required")`.
    3. Return the cleaned tenant ID.
    """
    # Dummy validation of tenant ID

    if x_tenant_id.strip().lower() not in ["micromine", "weir"]:
        raise HTTPException(status_code=400, detail="Invalid Tenant ID")
    return x_tenant_id.strip().lower()


@router.post("/documents", response_model=DocumentResponse, status_code=201)
def create_document(
    payload: DocumentCreateRequest,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """Register a website URL for the authenticated tenant.

    TODO:
    1. Call `doc = register_document(db, tenant_id, payload)`.
    2. Return `DocumentResponse.model_validate(doc)`.
    """
    try:
        doc = register_document(db, tenant_id, payload)
        return DocumentResponse.model_validate(doc)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Document ID: {str(e)}")


@router.get("/documents", response_model=list[DocumentResponse])
def get_documents(
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    """List all documents belonging to the authenticated tenant.

    TODO:
    1. Call `docs = list_documents(db, tenant_id)`.
    2. Return `[DocumentResponse.model_validate(d) for d in docs]`.
    """
    try:
        docs = list_documents(db, tenant_id)
        return [DocumentResponse.model_validate(d) for d in docs]  
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error fetching documents: {str(e)}")


@router.post("/documents/{document_id}/ingest", response_model=IngestResponse)
async def trigger_ingest(
    document_id: str,
    max_urls: int | None = Query(
        default=300,
        ge=1,
        description="Max pages to ingest when source_url is a .xml sitemap",
    ),
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
) -> IngestResponse:
    """Ingest (or idempotently re-ingest) a registered document.

    Note: Kept `async def` so Playwright `await load_page(...)` runs directly on
    FastAPI's event loop (never call `asyncio.run()` inside a FastAPI route).

    TODO:
    1. Call `return await ingest_document(db, tenant_id, document_id)` inside a `try` block.
    2. Map exceptions to clean HTTP status codes:
       - `DocumentNotFoundError` -> `HTTPException(status_code=404, detail=...)`
       - `ValueError` -> `HTTPException(status_code=422, detail=...)`
       - `LLMTimeoutError` -> `HTTPException(status_code=504, detail=...)`
       - `LLMProviderError` -> `HTTPException(status_code=502, detail=...)`
       - `RuntimeError` (e.g. Playwright fetch error) -> `HTTPException(status_code=502, detail=...)`
    """

    try:
        res = await ingest_document(
            db, tenant_id, document_id, max_sitemap_urls=max_urls
        )
        return res
    except DocumentNotFoundError:
        raise HTTPException(status_code=404, detail=f"Document not found {document_id}")
    except ValueError:
        raise HTTPException(status_code=422, detail=f"Invalid document {document_id}")
    except LLMTimeoutError:
        raise HTTPException(status_code=504, detail=f"LLM timeout for document {document_id}")
    except LLMProviderError:
        raise HTTPException(status_code=502, detail=f"LLM provider error for document {document_id}")
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=f"Runtime error: {str(e)}")


@router.post("/rag/query", response_model=RagQueryResponse)
def rag_query(
    payload: RagQueryRequest,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
) -> RagQueryResponse:
    """Query indexed chunks for the authenticated tenant using pgvector cosine search.

    TODO:
    1. Call `results = query_chunks(db, tenant_id, payload.query, top_k=payload.top_k, equipment_id=payload.equipment_id)`
       inside a `try` block.
    2. Map `ValueError` -> 422, `LLMTimeoutError` -> 504, `LLMProviderError` -> 502.
    3. Return `RagQueryResponse(tenant_id=tenant_id, query=payload.query, results=results)`.
    """
    try:
        if payload.mode == "hybrid":
            results = query_chunks_hybrid(
                db,
                tenant_id,
                payload.query,
                top_k=payload.top_k,
                equipment_id=payload.equipment_id,
            )
        elif payload.mode == "hybrid_rerank":
            # Two-stage retrieval: combine Vector + FTS via RRF, then rerank top candidates
# jointly against the query using the selected reranker (Gemini or local Cross-Encoder).
            results = query_chunks_hybrid_rerank(
                db,
                tenant_id,
                payload.query,
                top_k=payload.top_k,
                equipment_id=payload.equipment_id,
                reranker=payload.reranker,
            )
        else:
            results = query_chunks(
                db,
                tenant_id,
                payload.query,
                top_k=payload.top_k,
                equipment_id=payload.equipment_id,
            )
        return RagQueryResponse(tenant_id=tenant_id, query=payload.query, results=results)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid query")
    except LLMTimeoutError:
        raise HTTPException(status_code=504, detail="LLM timeout")
    except LLMProviderError:
        raise HTTPException(status_code=502, detail="LLM provider error")


def get_llm_adapter() -> GeminiAdapter:
    return GeminiAdapter()


@router.post("/rag/answer", response_model=RagLLMResponse)
def rag_answer(
    payload: RagQueryRequest,
    tenant_id: str = Depends(get_tenant_id),
    db: Session = Depends(get_db),
    adapter: GeminiAdapter = Depends(get_llm_adapter),
) -> RagLLMResponse:
    """Retrieve chunks and return a grounded Gemini answer with verified citations.

    TODO:
    1. Call `answer_query(db, tenant_id, payload.query, adapter, top_k=payload.top_k, equipment_id=payload.equipment_id)`
       inside a `try` block.
    2. Map `ValueError` -> 422, `LLMTimeoutError` -> 504, `LLMProviderError` -> 502.
    3. Return the `RagLLMResponse`.
    """
    try:
        res =  answer_query(
            db,
            tenant_id,
            payload.query,
            adapter,
            top_k=payload.top_k,
            equipment_id=payload.equipment_id,
            mode=payload.mode,
            reranker=payload.reranker,
        )
        print(res.model_dump())
        return res
        
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except LLMTimeoutError:
        raise HTTPException(status_code=504, detail="LLM timeout")
    except LLMProviderError:
        raise HTTPException(status_code=502, detail="LLM provider error")

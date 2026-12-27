"""Database persistence and RAG pipeline service layer (tenant-scoped)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.model.rag import (
    DocumentCreateRequest,
    IngestResponse,
    RetrievedChunk,
)
from app.persistence.models import Chunk, Document, EMBEDDING_DIMENSIONS
from app.rag.chunker import chunk_page
from app.rag.embeddings import embed_chunks, embed_query
from app.rag.extract import fetch_sitemap_urls, load_page, load_pages


class DocumentNotFoundError(Exception):
    """Raised when a document does not exist for the given tenant."""
    def __init__(self, document_id: str):
        self.document_id = document_id


def register_document(
    db: Session,
    tenant_id: str,
    payload: DocumentCreateRequest,
) -> Document:
    """Register a new document URL for a tenant with status='registered'.

    TODO:
    1. Create a `Document` ORM instance:
       - `tenant_id=tenant_id`
       - `source_url=payload.source_url`
       - `language=payload.language`
       - `equipment_id=payload.equipment_id`
       - `status="registered"`
    2. Call `db.add(doc)`, `db.commit()`, and `db.refresh(doc)`.
    3. Return `doc`.
    """
    doc = Document(
        tenant_id=tenant_id,
        source_url=payload.source_url,
        language=payload.language,
        equipment_id=payload.equipment_id,
        status="registered",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_documents(db: Session, tenant_id: str) -> list[Document]:
    """Return all documents belonging strictly to `tenant_id`, newest first.

    TODO:
    1. Query `Document` filtered strictly by `Document.tenant_id == tenant_id`.
    2. Order by `Document.created_at.desc()`.
    3. Return `.all()`.
    """
    docs = db.query(Document).filter(Document.tenant_id == tenant_id).order_by(Document.created_at.desc()).all()
    return docs


async def ingest_document(
    db: Session,
    tenant_id: str,
    document_id: str,
    *,
    max_sitemap_urls: int = 10,
) -> IngestResponse:
    """Fetch, chunk, embed, and idempotently persist chunks for a tenant's document.

    Supports both single page URLs and XML sitemaps (`.xml`). For sitemaps,
    fetches up to `max_sitemap_urls` pages in the document's target language
    and preserves each chunk's exact sub-page `source_url`.
    """
    fetched_doc = db.query(Document).filter(Document.tenant_id == tenant_id, Document.id == document_id).first()
    if fetched_doc is None:
        raise DocumentNotFoundError(document_id)

    is_sitemap = fetched_doc.source_url.lower().rstrip("/").endswith(".xml")

    try:
        if is_sitemap:
            sitemap_urls = fetch_sitemap_urls(
                fetched_doc.source_url,
                language=fetched_doc.language,
                max_urls=max_sitemap_urls,
            )
            if not sitemap_urls:
                raise ValueError("No matching URLs found in sitemap")
            pages = await load_pages(
                sitemap_urls,
                language=fetched_doc.language,
                force_reload=True,
            )
        else:
            pages = [
                await load_page(
                    fetched_doc.source_url,
                    language=fetched_doc.language,
                    force_reload=True,
                )
            ]

        text_chunks = []
        global_chunk_index = 0
        for page in pages:
            for chunk in chunk_page(page):
                chunk.chunk_index = global_chunk_index
                text_chunks.append(chunk)
                global_chunk_index += 1

        if not text_chunks:
            raise ValueError("No content chunks extracted")

        vector_of_chunks = embed_chunks(
            [c.content for c in text_chunks],
            task_type="RETRIEVAL_DOCUMENT",
        )

        # Idempotent DB replacement inside a single transaction
        try:
            db.query(Chunk).filter(
                Chunk.tenant_id == tenant_id,
                Chunk.document_id == fetched_doc.id,
            ).delete()
            chunks = []
            for text_chunk, vector in zip(text_chunks, vector_of_chunks, strict=True):
                chunks.append(
                    Chunk(
                        document_id=fetched_doc.id,
                        tenant_id=tenant_id,
                        chunk_index=text_chunk.chunk_index,
                        source_url=text_chunk.source_url,
                        section=text_chunk.section,
                        language=text_chunk.language or fetched_doc.language,
                        equipment_id=fetched_doc.equipment_id,
                        content=text_chunk.content,
                        embedding=vector,
                    )
                )
            db.add_all(chunks)
            # Keep sitemap URL intact so re-ingestion remains idempotent; update single-page redirects
            if not is_sitemap:
                fetched_doc.source_url = pages[0].final_url
                fetched_doc.language = pages[0].language
            fetched_doc.status = "ingested"
            db.commit()
            db.refresh(fetched_doc)
            return IngestResponse(
                document_id=fetched_doc.id,
                tenant_id=fetched_doc.tenant_id,
                source_url=fetched_doc.source_url,
                language=fetched_doc.language,
                status=fetched_doc.status,
                chunk_count=len(text_chunks),
                embedding_dimensions=EMBEDDING_DIMENSIONS,
            )
        except Exception:
            db.rollback()
            raise
    except Exception:
        fetched_doc.status = "failed"
        db.commit()
        raise


def query_chunks(
    db: Session,
    tenant_id: str,
    query: str,
    *,
    top_k: int = 5,
    equipment_id: str | None = None,
) -> list[RetrievedChunk]:
    """Run pgvector cosine similarity search strictly pre-filtered by `tenant_id`.

    TODO:
    1. Embed the user query: `query_vector = embed_query(query)`.
    2. Compute pgvector cosine distance expression:
       `distance = Chunk.embedding.cosine_distance(query_vector)`
    3. Build query selecting `(Chunk, distance)`:
       - Strict tenant pre-filter: `.filter(Chunk.tenant_id == tenant_id)`
       - Optional equipment filter: if `equipment_id`, `.filter(Chunk.equipment_id == equipment_id)`
       - Order by `distance.asc()` and `.limit(top_k)`.
    4. Convert each `(chunk, dist)` row into `RetrievedChunk(...)` where:
       - `chunk_id=chunk.id`
       - `score=round(1.0 - float(dist), 4)`  (cosine similarity = 1 - cosine distance)
    5. Return the list of `RetrievedChunk`.
    """
    # 1. Embed the user query into a 768-dim unit vector
    query_vector = embed_query(query)

    # 2. Define the pgvector cosine & Euclidean (L2) distance SQL expressions
    # cosine-distance is between 0 and 2 (where 0 is same vector and 2 is opposite vector) to
    # convert into similarity score we use 1 - cosine-distance which will be between -1 and 1 with 1 being same vector and -1 being opposite vector
    cosine_dist = Chunk.embedding.cosine_distance(query_vector)
    l2_dist = Chunk.embedding.l2_distance(query_vector)

    # 3. Start the query with strict tenant pre-filtering
    stmt = db.query(Chunk, cosine_dist, l2_dist).filter(Chunk.tenant_id == tenant_id)

    # 4. Optionally filter by equipment_id within the same tenant
    if equipment_id:
        stmt = stmt.filter(Chunk.equipment_id == equipment_id)

    # 5. Sort by smallest cosine distance (highest similarity) and take top_k
    rows = stmt.order_by(cosine_dist.asc()).limit(top_k).all()

    # 6. Convert each (Chunk, cos_d, l2_d) row into a RetrievedChunk schema
    results: list[RetrievedChunk] = []
    for chunk, cos_d, l2_d in rows:
        cos_distance = max(0.0, min(2.0, round(float(cos_d), 4)))
        cos_similarity = max(-1.0, min(1.0, round(1.0 - float(cos_d), 4)))
        euclid_distance = max(0.0, round(float(l2_d), 4))
        results.append(
            RetrievedChunk(
                chunk_id=chunk.id,
                document_id=chunk.document_id,
                chunk_index=chunk.chunk_index,
                source_url=chunk.source_url,
                section=chunk.section,
                language=chunk.language,
                equipment_id=chunk.equipment_id,
                content=chunk.content,
                cosine_distance=cos_distance,
                cosine_similarity=cos_similarity,
                euclidean_distance=euclid_distance,
            )
        )

    return results

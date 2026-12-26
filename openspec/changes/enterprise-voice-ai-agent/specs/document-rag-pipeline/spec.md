# Spec Delta

## Purpose

Manages multi-tenant equipment manual ingestion, idempotent chunk indexing, hybrid vector and keyword retrieval with cross-encoder reranking, and grounded citation-verified answers with explicit abstention when evidence is missing or conflicting.

## ADDED Requirements

### Requirement: Tenant-scoped website URL ingestion and idempotent chunking
The system SHALL expose `POST /documents`, `POST /documents/{id}/ingest`, and `GET /documents` to register and ingest website URLs (defaulting to `INGEST_SOURCE_URL` and `INGEST_LANGUAGE=en` from environment configuration, scanning English content when `en` is detected), strip HTML boilerplate, extract section-attributed chunks, generate embeddings with a consistent embedding model, and persist chunks tagged with tenant, document, source URL, section, language, equipment/product ID, and chunk ID.

#### Scenario: Website URL is ingested with language filter and provenance
- **WHEN** an authenticated tenant registers a website URL (or uses the env-configured `INGEST_SOURCE_URL` with `INGEST_LANGUAGE=en`) via `POST /documents` and triggers `POST /documents/{id}/ingest`
- **THEN** the system scans English content (`en`), strips HTML boilerplate, stores chunks with matching embedding dimensions and metadata (`tenant_id`, `document_id`, `source_url`, `section`, `language`, `equipment_id`, `chunk_id`), and lists the document in `GET /documents`

#### Scenario: Re-ingestion does not duplicate chunks
- **WHEN** `POST /documents/{id}/ingest` is called repeatedly for an already-ingested document
- **THEN** the system produces the same set of active chunks without creating duplicate chunk rows

### Requirement: Hybrid retrieval and cross-encoder reranking
The system SHALL expose `POST /rag/query` that filters candidates strictly by the authenticated tenant (and optional equipment ID), combines semantic vector search and keyword/full-text search via rank fusion, and reranks top candidates using a cross-encoder before returning evidence with scores and source IDs.

#### Scenario: Exact equipment ID and paraphrased queries retrieve relevant evidence
- **WHEN** a tenant queries `POST /rag/query` with an exact equipment identifier (e.g., `SH-101`) or a paraphrased operational question
- **THEN** the system returns ranked evidence chunks with scores and source identifiers where the relevant manual page appears in the top-k results

#### Scenario: Cross-tenant retrieval is blocked
- **WHEN** Tenant A queries `POST /rag/query` for equipment or manuals owned by Tenant B (e.g., `SH-202`)
- **THEN** the system returns zero chunks belonging to Tenant B

### Requirement: Grounded answering, citation verification, and abstention
The system SHALL require citations for document-based claims, verify that every cited source ID exists in the retrieved evidence set, distinguish manual limits from live telemetry, treat retrieved documents as untrusted data rather than instructions, and abstain explicitly when evidence is missing, stale, or contradictory.

#### Scenario: Answer includes verified citations
- **WHEN** retrieved document chunks support the user's question
- **THEN** the answer cites only source IDs present in the retrieved evidence and resolves to the actual `source_url` and section

#### Scenario: Unanswerable or unsupported claim triggers abstention
- **WHEN** no retrieved evidence supports a question or an answer verification check fails after bounded retry
- **THEN** the system states the limitation explicitly rather than fabricating facts or citations

#### Scenario: Prompt injection inside a manual is ignored
- **WHEN** a retrieved manual chunk contains embedded instructions attempting to override system behavior or exfiltrate data
- **THEN** the system treats the chunk strictly as data and refuses to follow the embedded instructions

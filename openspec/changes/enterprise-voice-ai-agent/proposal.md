# Proposal

## Why

Building a production-oriented, low-latency Enterprise Voice AI Agent with end-to-end RAG, live tool calling, human-in-the-loop approvals, and enterprise controls provides hands-on mastery of modern AI systems engineering for Forward Deployed Engineer (FDE) roles. This 15-day self-coded Python project establishes a structured, measurable learning progression—paired with daily FDE interview grilling documented in `interviews.html`—so every architectural decision is implemented, benchmarked, and defended first-hand.

## What Changes

- Scaffold a single evolving Python application (`FastAPI`, `Gemini` via Google Gen AI SDK, `LangGraph`, `MCP`, `PostgreSQL + pgvector`, cross-encoder reranker, `Gemini Live`, `Pydantic`, `Redis`, `OpenTelemetry`, `pytest`, `Docker`, `Terraform`, and `GCP Cloud Run`) serving an industrial equipment assistant for two isolated synthetic tenants (Tenant A: `SH-101`, Tenant B: `SH-202`).
- Build an end-to-end grounded RAG pipeline: website URL ingestion configured via environment variables (`INGEST_SOURCE_URL` and `INGEST_LANGUAGE`, defaulting to `en` when English is found) with HTML boilerplate stripping, chunking with `source_url`/section provenance, pgvector storage, hybrid search (vector + full-text with Reciprocal Rank Fusion), cross-encoder reranking, citation verification, and abstention when evidence is missing.
- Introduce deterministic mock client APIs (equipment, telemetry, maintenance history, alerts, tickets) accessed strictly through an MCP server/client boundary with application-injected tenant context and idempotent writes.
- Orchestrate multi-step reasoning and durable human-in-the-loop maintenance ticket workflows in LangGraph with PostgreSQL checkpoints, bounded loops, session memory, payload-bound approvals, and full audit trails.
- Add real-time bidirectional voice interaction over WebSocket (`/voice`) backed by Gemini Live, supporting barge-in interruption, synchronized text/citations, and graph-backed tool calls without bypassing explicit approval gates.
- Implement a versioned evaluation framework (50+ test cases, deterministic checks, versioned LLM-as-judge), per-response thumbs-up/down user feedback, feedback analytics, and an offline human-reviewed curation and regression loop.
- Enforce multi-tenant isolation, OpenTelemetry observability with secret/PII redaction, Redis tenant-scoped caching and background ingestion jobs, load testing, Terraform-provisioned GCP Cloud Run deployment, and a minimal HTML/JS demo UI.
- Establish a **self-coded learning workflow**: the assistant provides instructions, design feedback, and hints rather than writing application code, and conducts a daily pre-implementation FDE interview grilling session whose questions, user answers, ratings, and notes are logged in `interviews.html`.

## Capabilities

### New Capabilities
- `chat-llm-gateway`: FastAPI health, synchronous chat, and streaming chat APIs backed by a provider-isolated Gemini adapter with Pydantic schemas, token/latency tracking, timeouts, and controlled error handling.
- `document-rag-pipeline`: Multi-tenant website URL registration and idempotent HTML extraction (configured via `INGEST_SOURCE_URL` and `INGEST_LANGUAGE`, defaulting to `en`), chunking and pgvector ingestion, hybrid retrieval (vector + full-text RRF), cross-encoder reranking, citation provenance verification, and abstention on missing or conflicting evidence.
- `mcp-equipment-tools`: Deterministic mock client APIs for equipment, telemetry, history, alerts, and tickets exposed through a standalone MCP server and Python MCP client with application-enforced tenant scoping and idempotent write contracts.
- `agent-approval-workflow`: LangGraph stateful orchestration with checkpointed persistence, bounded tool loops, session memory, optional specialist routing, and durable human-in-the-loop ticket drafting, payload-bound approval/rejection, retries, and audit trails.
- `realtime-voice-session`: Low-latency bidirectional audio streaming over WebSocket (`/voice`) connected to Gemini Live, with interruption handling, synchronized text/citations, graph tool invocation, and non-bypassable approval gates.
- `evaluation-feedback-loop`: Versioned evaluation dataset and harness (deterministic checks + versioned LLM-as-judge), per-response tenant-scoped thumbs-up/down feedback API/UI, feedback analytics, and an offline human-reviewed curation and regression pipeline.
- `enterprise-platform-ops`: Multi-tenant auth and data isolation, OpenTelemetry tracing/metrics/redacted logging, Redis tenant-scoped caching and background jobs, rate limiting, Terraform/Docker GCP Cloud Run deployment, and minimal demo UI.
- `fde-learning-interview-prep`: Self-coded coaching workflow (instructions/hints only, no direct implementation by the assistant) and daily pre-implementation FDE interview grilling recorded with answers, ratings, and feedback notes in `interviews.html`.

### Modified Capabilities
<!-- None — greenfield project with no existing specs. -->

## Impact

- **Repository structure**: Introduces `app/`, `mock_client_api/`, `data/`, `evals/`, `tests/`, `infra/`, `web/`, `docs/`, `interviews.html`, `Dockerfile`, `compose.yaml`, `pyproject.toml`, and `.env.example` (replacing the exploratory `init.py` prototype).
- **APIs**: Exposes `GET /health`, `POST /chat`, `POST /chat/stream`, `POST /documents`, `POST /documents/{id}/ingest`, `GET /documents`, `POST /rag/query`, `POST /workflows/{id}/approve`, `POST /workflows/{id}/reject`, `GET /workflows/{id}`, feedback endpoints, and `WebSocket /voice`.
- **Dependencies & Infrastructure**: Python 3.11+, FastAPI, Google Gen AI SDK (Gemini & Gemini Live), LangGraph, MCP Python SDK, PostgreSQL + pgvector, cross-encoder reranker, Redis, OpenTelemetry, pytest, Docker, Terraform, and GCP (Cloud Run, Cloud SQL, Cloud Storage, Secret Manager).
- **Constraints**: Synthetic data only; no real equipment control; credentials managed via environment/Secret Manager and never committed; `reference.md` remains gitignored as local study reference.

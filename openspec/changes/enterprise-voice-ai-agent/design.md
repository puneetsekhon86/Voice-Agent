# Design

## Context

This is a greenfield Python repository (`/Users/puneet/LEARNINGS/Voice-Agent`) currently containing only `reference.md` (gitignored study guide), `openspec/config.yaml`, and a placeholder `init.py`. See `proposal.md` for motivation and scope.

Constraints shaping this design:
- **Language & Stack**: Python 3.11+, FastAPI, Google Gen AI SDK (Gemini & Gemini Live), LangGraph, MCP Python SDK, PostgreSQL + pgvector, cross-encoder reranker, Pydantic, Redis, OpenTelemetry, pytest, Docker, Terraform, GCP Cloud Run, and a plain HTML/JS demo UI (no Node.js backend).
- **Synthetic Multi-Tenant Domain**: Tenant A owns `SH-101` (live hydraulic temp `95°C`, manual max `85°C`, two prior incidents); Tenant B owns `SH-202`. No real equipment control or real customer data.
- **Self-Coded FDE Coaching Mode**: All application code is written by the learner using instructions, hints, and reviews; daily pre-implementation FDE interview grilling is logged in `interviews.html`.

## Goals / Non-Goals

**Goals:**
- Evolve a single cohesive Python codebase across 15 daily vertical slices (Days 1–5 foundation, Days 6–10 reliability/voice/evals/durable workflows, Days 11–15 enterprise/observability/perf/GCP/demo).
- Enforce strict separation between LLM reasoning (proposing tool calls / drafting responses) and deterministic application control (authentication, tenant scoping, schema validation, approval enforcement, idempotent writes).
- Provide measurable baselines and regression gates across retrieval (`recall@5`, `MRR`), grounding, tool accuracy, voice latency, system p50/p95/p99 latency, and cost per successful task.

**Non-Goals:**
- Production certification or real industrial equipment control.
- Automatic model fine-tuning or deployment triggered by raw user votes.
- Building a heavy frontend SPA framework (plain HTML/JS in `web/` suffices).

## Decisions

### 1. Monolithic Evolving FastAPI Application + Separate Mock Client API & MCP Server
- **Choice**: Keep the core application in `app/` (`api/`, `models/`, `llm/`, `rag/`, `agents/`, `mcp/`, `workflows/`, `persistence/`, `observability/`), with `mock_client_api/` and the MCP server as separate processes/modules.
- **Rationale**: Preserves clean protocol boundaries (MCP host/client/server vs. external client system) without microservices overhead during a 15-day build.
- **Alternatives considered**: Embedding mock equipment data directly inside FastAPI routes (rejected because it hides real timeout, auth, and idempotency failure modes).

### 2. PostgreSQL + pgvector as Unified Operational, Vector, and Checkpoint Store + URL Extraction
- **Choice**: Use a single PostgreSQL instance (with `pgvector` and full-text search `tsvector`) for documents, chunks, embeddings, sessions, LangGraph checkpoints, workflows, audit logs, responses, user feedback, judge results, and curated examples. Extract content from website URLs configured via `INGEST_SOURCE_URL` and `INGEST_LANGUAGE` (defaulting to `en` when English is found), stripping HTML boilerplate and storing `source_url`, `section`, and `language` metadata for citations and voice Q&A.
- **Rationale**: Simplifies transactional consistency, tenant-scoped pre-filtering (`WHERE tenant_id = :tid`), hybrid search (BM25/FTS + cosine distance in SQL), and GCP Cloud SQL deployment, while allowing immediate ingestion of real product documentation websites without requiring external PDFs.
- **Alternatives considered**: Separate managed vector DB (Pinecone/Qdrant) + Postgres (rejected to reduce operational moving parts and avoid cross-store tenant/consistency drift); PDF-only ingestion (replaced with URL extraction so real website features can be queried directly via text and voice).

### 3. Hybrid Retrieval (Vector + Postgres FTS + RRF) + Cross-Encoder Reranking
- **Choice**: Retrieve top ~20 candidates from both pgvector cosine similarity and PostgreSQL full-text search, fuse with Reciprocal Rank Fusion (RRF), then rerank to top ~5 with a cross-encoder.
- **Rationale**: Industrial equipment IDs (`SH-101`, `SH-202`) and exact error codes favor lexical matching, while troubleshooting descriptions favor semantic embeddings. Reranking boosts precision before generation.
- **Alternatives considered**: Vector-only retrieval (kept as Day 2 baseline for empirical comparison on Day 3).

### 4. LangGraph with PostgreSQL Checkpointing & Human-in-the-Loop Interrupts
- **Choice**: Model orchestration as an explicit LangGraph state machine (`route -> retrieve/tools -> compose -> verify -> answer OR draft ticket -> interrupt -> approve/reject -> execute -> receipt`) backed by Postgres checkpoints and a strict tool-step cap.
- **Rationale**: Checkpoints allow pending approvals and multi-turn conversations to survive process restarts; explicit interrupts guarantee no write executes without authenticated human sign-off bound to the exact payload.
- **Alternatives considered**: Stateless tool-calling loop in FastAPI (rejected because approvals would be lost on restart and loop termination/auditability are harder to guarantee).

### 5. Backend-Proxied Gemini Live over WebSocket (`/voice`)
- **Choice**: Stream browser microphone audio to FastAPI `WebSocket /voice`, which proxies bidirectional audio to Gemini Live and dispatches tool calls into the existing LangGraph/RAG/MCP layer while returning synchronized text/citations to the UI.
- **Rationale**: Keeps provider credentials off the browser, reuses the exact same tenant-scoped RAG/MCP/approval logic, and enforces that spoken requests cannot bypass the explicit ticket approval gate.
- **Alternatives considered**: Direct browser-to-Gemini Live connection or cascaded STT → LLM → TTS (direct browser exposes credentials/bypasses backend tenant controls; cascaded pipeline adds latency compared to native speech-to-speech, though tradeoffs are explicitly studied on Day 7).

### 6. Deterministic Checks First, Versioned LLM-as-Judge Second, Offline Human Curation
- **Choice**: Run deterministic assertions (citation existence, tool selection, approval integrity, tenant isolation) before calling a versioned LLM-as-judge (`judge_model`, `judge_prompt_version`, structured Pydantic output). Store user feedback (`responses`, `feedback`, `judge_results`, `curated_examples`) separately and require human review + redaction + conversation-level deduplicated splitting before adding to held-out datasets.
- **Rationale**: LLM judges are noisy and uncalibrated; raw user votes are self-selected signals, not supervised ground truth.
- **Alternatives considered**: Relying solely on LLM-as-judge or auto-fine-tuning on thumbs-up/down (rejected due to hallucinated judge agreement and data poisoning/leakage risks).

### 7. Redis for Tenant-Scoped Caching and Background Ingestion Jobs
- **Choice**: Use Redis for tenant-prefixed cache keys (with strict TTL/invalidation) and background document ingestion job coordination; keep live telemetry uncached unless bounded by an explicit freshness policy.
- **Rationale**: Prevents slow PDF embedding/ingestion from blocking HTTP requests while avoiding cross-tenant cache poisoning or stale safety readings.

### 8. Daily FDE Interview Grilling & `interviews.html` Knowledge Log
- **Choice**: Maintain a standalone, cleanly styled `interviews.html` at the repo root updated after each day's pre-implementation grilling session with Day/Topic, Questions, User Answers, Ratings (e.g., 1–5), and FDE Coaching Notes.
- **Rationale**: Creates a durable, visual interview-prep portfolio alongside the codebase without adding build tooling dependencies.

## Risks / Trade-offs

- **[Scope creep across 15 days]** → Prioritize the vertical slice (Must-haves: text chat, cited RAG, MCP read tools, LangGraph approval, evals, tenant isolation, reproducible demo); treat multi-agent delegation, semantic caching, and fine-tuning as stretch goals if time runs short.
- **[Prompt injection via manuals or tool outputs]** → Treat all retrieved chunks and tool payloads as untrusted data, verify citations deterministically against retrieved IDs, and enforce all authorization/write gates in Python application code outside the LLM.
- **[Duplicate tickets on partial failure/timeouts]** → Require idempotency keys on `create_maintenance_ticket`, never blindly retry writes after timeout without reconciling status first, and bind approval to a hash/snapshot of the exact payload.
- **[Cross-tenant data or cache leakage]** → Derive `tenant_id` solely from verified auth context, include `tenant_id` in every SQL `WHERE` clause and Redis key, and gate CI on automated cross-tenant isolation tests.
- **[Cloud cost & SDK version drift]** → Pin dependency versions in `pyproject.toml`, verify current Google Gen AI / Gemini Live SDK docs before coding Day 1 and Day 7, and configure GCP budget alerts, Cloud Run scaling limits, and a Terraform teardown script.

## Migration Plan

1. **Local Development (Days 1–13)**: Run PostgreSQL (`pgvector`) and Redis via `compose.yaml`; manage schema migrations cleanly in `app/persistence/`.
2. **Cloud Deployment (Day 14)**: Provision GCP dev environment (Cloud Run, Cloud SQL with pgvector, Cloud Storage, Secret Manager) via Terraform in `infra/`; run DB migrations, deploy containerized API/worker, verify smoke tests + restart durability + rollback procedure.
3. **Teardown**: Maintain documented `terraform destroy` / cleanup steps in `docs/` so cloud charges do not linger after the demo.

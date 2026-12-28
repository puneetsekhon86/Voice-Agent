# Tasks

> **Self-Coded Coaching Rule:** Complete task `X.1` (FDE interview grilling + `interviews.html` update) **before** coding each day. The assistant provides instructions, hints, and code reviews; the learner writes all application code.

## 1. Day 1 — Python, FastAPI, and Gemini

- [x] 1.1 Complete Day 1 FDE interview grilling (tokens, embeddings vs. tokens, context window, logits/softmax, temperature, system instructions, structured output, streaming, stateless APIs) and log questions, answers, ratings, and notes in `interviews.html` (verify `interviews.html` renders cleanly in a browser).
- [x] 1.2 Initialize Python virtual environment, `pyproject.toml` with pinned dependencies, `.env.example`, and `app/` skeleton (`app/main.py`, `app/config.py`, `app/models/`, `app/llm/`); verify `uvicorn app.main:app` boots cleanly and `GET /health` returns HTTP 200.
- [x] 1.3 Implement provider-isolated Gemini adapter (`app/llm/`) and `POST /chat` with Pydantic structured response (`answer`, `citations`, `request_id`), provider-reported token usage, latency capture, request timeouts, and controlled error handling; verify valid requests return 200, malformed input returns 422, and simulated timeout returns a controlled error without secrets in logs.
- [ ] 1.4 Implement `POST /chat/stream` emitting incremental chunks cleanly; add `pytest` unit tests with a mocked model and document setup + sample request/response in `README.md` (verify `pytest` passes).

## 2. Day 2 — Embeddings and Basic RAG

- [x] 2.1 Complete Day 2 FDE interview grilling (embeddings, cosine similarity, chunking, top-k, metadata, retrieval vs. generation) and log the session in `interviews.html`.
- [x] 2.2 Configure local PostgreSQL with `pgvector` via `compose.yaml`, add `INGEST_SOURCE_URL` and `INGEST_LANGUAGE=en` to `.env.example` and `app/config.py`, and define database tables/migrations in `app/persistence/` (storing `tenant_id`, `document_id`, `source_url`, `section`, `language`, `equipment_id`, `chunk_id`, and vector); verify pgvector extension and schema apply cleanly.
- [x] 2.3 Implement website URL fetching with language scanning (default `en` when found, sending `Accept-Language` and checking HTML `lang`/routes), HTML boilerplate stripping, fixed-size overlapping chunking preserving `source_url` and section headings, embedding generation, and `POST /documents`, `POST /documents/{id}/ingest`, `GET /documents`, `POST /rag/query` with strict tenant pre-filtering; verify stored chunk dimensions, idempotent re-ingestion (no duplicate chunks), and zero cross-tenant leakage.
- [ ] 2.4 Ground Gemini answers on retrieved top-k chunks with `source_url`/section citations and create a small retrieval test suite (5 known questions, 1 unanswerable question, 1 cross-tenant test); verify `pytest` passes and citations resolve to actual source sections.

## 3. Day 3 — Advanced Retrieval

- [x] 3.1 Complete Day 3 FDE interview grilling (keyword vs. semantic search, BM25/PostgreSQL FTS, Reciprocal Rank Fusion, cross-encoder reranking, metadata filters, query rewriting, parent-child chunks) and log the session in `interviews.html`.
- [ ] 3.2 Add PostgreSQL full-text search alongside pgvector similarity search, combine candidates using Reciprocal Rank Fusion (RRF), apply tenant and equipment metadata filters, and integrate a cross-encoder reranker (plus optional query rewriting) in `app/rag/`; verify unit tests cover RRF scoring and metadata filtering.
- [ ] 3.3 Build a 15+ question retrieval benchmark (exact equipment IDs like `SH-101`, paraphrases, similar equipment) and measure `recall@k`, `MRR`, and latency across vector-only, hybrid, and hybrid+rerank; record the comparison table and justified default configuration in `docs/decisions.md` and verify the benchmark script runs reproducibly.

## 4. Day 4 — MCP and Client APIs

- [ ] 4.1 Complete Day 4 FDE interview grilling (MCP host/client/server, tool discovery, schemas, resources/prompts, function calling vs. MCP, authorization boundaries) and log the session in `interviews.html`.
- [ ] 4.2 Build standalone deterministic `mock_client_api/` service providing equipment details, live telemetry (`SH-101` at 95°C), maintenance history (2 prior incidents), active alerts, and idempotent ticket creation for Tenant A and Tenant B; verify endpoints and idempotency keys with integration tests.
- [ ] 4.3 Implement a separate Python MCP server exposing `get_equipment_details`, `get_equipment_telemetry`, `get_maintenance_history`, `get_active_alerts`, and `create_maintenance_ticket` with Pydantic validation, timeouts, and controlled errors, plus a Python MCP client in `app/mcp/` injecting authenticated tenant context from the application (never model arguments); verify tool discovery, read tool calls, timeout handling, cross-tenant rejection, and write blocking via `pytest`.

## 5. Day 5 — LangGraph Agent and Approval

- [ ] 5.1 Complete Day 5 FDE interview grilling (LangGraph state, nodes, edges, conditional routing, checkpoints, interrupts, tool loops, fixed workflow vs. model decisions) and log the session in `interviews.html`.
- [ ] 5.2 Implement the LangGraph agent in `app/agents/` with persisted PostgreSQL checkpoints, explicit-then-model routing (RAG, MCP read tools, or both), bounded tool-step limit, and human-in-the-loop interrupt before `create_maintenance_ticket`; verify document-only, live-only, combined, missing-evidence, and loop-limit scenarios pass in `pytest`.
- [ ] 5.3 Implement payload-bound approval/rejection endpoints (`GET /workflows/{id}`, `POST /workflows/{id}/approve`, `POST /workflows/{id}/reject`) with stable workflow IDs and idempotent execution; verify process restart while pending, rejected approval, approved execution, and duplicate resume produce exactly one ticket (demonstrate full `SH-101` milestone scenario).

## 6. Day 6 — Grounding and Hallucination Mitigation

- [ ] 6.1 Complete Day 6 FDE interview grilling (faithfulness, evidence coverage, abstention, source provenance, conflicting/stale data, prompt injection, limits of model-based verification) and log the session in `interviews.html`.
- [ ] 6.2 Attach source IDs and timestamps to all evidence, enforce deterministic citation existence checks against retrieved chunks, add an evidence-based verification step with bounded retry, distinguish live telemetry from manual limits, and return explicit abstention when evidence is insufficient; verify via unit and integration tests.
- [ ] 6.3 Add an abstention and adversarial test suite covering unsupported claims, nonexistent citations, conflicting manuals, stale telemetry, missing data, and prompt-injection text embedded in a manual; verify unsupported-claim rate, correct abstentions, and false rejections are logged and passing in `pytest`.

## 7. Day 7 — Real-Time Voice

- [ ] 7.1 Complete Day 7 FDE interview grilling (speech-to-speech vs. STT/LLM/TTS, bidirectional audio streaming, VAD, barge-in interruptions, session lifecycle, latency budgets) and log the session in `interviews.html`.
- [ ] 7.2 Implement backend `WebSocket /voice` bridging browser microphone audio to Gemini Live (keeping all credentials server-side) and a minimal browser UI in `web/` for audio capture/playback; verify a basic audio round trip works cleanly.
- [ ] 7.3 Connect Gemini Live tool requests to the existing LangGraph/RAG/MCP layer, display synchronized text and citations alongside speech, handle barge-in interruptions, disconnects, mic denial, and tool timeouts, and enforce that spoken requests cannot bypass the explicit approval gate; verify aloud with manual + live telemetry questions and record end-of-utterance to first-audio latency.

## 8. Day 8 — Evaluation Framework, LLM-as-Judge, and User Feedback

- [ ] 8.1 Complete Day 8 FDE interview grilling (ground truth, retrieval recall/precision, faithfulness, answer relevance, tool accuracy, LLM-as-judge limitations, human feedback bias) and log the session in `interviews.html`.
- [ ] 8.2 Create a versioned 50-case evaluation dataset in `evals/` (document, live, combined, unanswerable, approval, tenant isolation) with fixed tool fixtures, plus a repeatable evaluation runner executing deterministic checks first and a versioned structured Pydantic LLM-as-judge second; verify deliberately breaking retrieval or routing triggers regression detection and outputs `recall@5`, tool accuracy, task success, groundedness, abstention accuracy, p50/p95 latency, and cost.
- [ ] 8.3 Persist `responses`, `feedback`, `judge_results`, and `curated_examples` tables with tenant scoping and add thumbs-up/down feedback API/UI (optional reason + correction, updatable vote without duplicates, unique `(response_id, user_id)`); verify voting, vote updates across restarts, cross-tenant denial, and judge vs. human agreement on a labeled sample.

## 9. Day 9 — Memory and Multi-Agent Design

- [ ] 9.1 Complete Day 9 FDE interview grilling (conversation state vs. long-term memory, checkpointing, summarization, supervisor/worker patterns, multi-agent latency/token overhead) and log the session in `interviews.html`.
- [ ] 9.2 Persist multi-turn sessions with bounded history and summarization so follow-up references ("it") resolve across restarts within tenant boundaries; verify follow-up resolution, concurrent sessions, and cross-tenant isolation in `pytest`.
- [ ] 9.3 Prototype document, equipment, and maintenance specialist nodes behind a LangGraph supervisor and benchmark task success, latency, tokens, and cost against the single-agent baseline on the Day 8 evaluation suite; document the comparison and decision in `docs/decisions.md` (keep the simpler architecture if performance is equal).

## 10. Day 10 — Durable Business Workflows

- [ ] 10.1 Complete Day 10 FDE interview grilling (human-in-the-loop durability, idempotency contracts, bounded backoff retries, write timeouts, partial failure reconciliation, audit trails) and log the session in `interviews.html`.
- [ ] 10.2 Harden `app/workflows/` for `draft -> approval -> execution -> receipt` with persisted state transitions, approver/timestamp audit records, payload-hash validation, approval expiry, bounded retries for transient errors, and timeout reconciliation against the client API idempotency contract (never blind-retrying writes).
- [ ] 10.3 Add failure-mode integration tests covering approval, rejection, expired approval, changed payload, duplicate request, crash after write, timeout, and process restart; verify zero duplicate tickets and complete audit records in `pytest`.

## 11. Day 11 — Multi-Tenancy

- [ ] 11.1 Complete Day 11 FDE interview grilling (tenant boundaries, authn/authz, tenant-scoped retrieval, RBAC, data retention, usage metering, defense-in-depth vs. prompt-based security) and log the session in `interviews.html`.
- [ ] 11.2 Implement tenant/user models, authenticated request context, role checks (e.g., approver/reviewer), per-tenant mock client credentials, database-level and application-level tenant scoping across documents, sessions, tools, caches, feedback, and audit records, plus per-tenant usage metering.
- [ ] 11.3 Add an automated cross-tenant security test suite verifying Tenant A cannot access Tenant B's documents, sessions, telemetry, tickets, feedback, or caches via guessed IDs, unauthorized approvals, or revoked credentials, and verify logs redact sensitive content (`pytest` passes with 0 leaks).

## 12. Day 12 — Observability and Feedback Analytics

- [ ] 12.1 Complete Day 12 FDE interview grilling (OpenTelemetry traces, spans, low-cardinality metrics, structured logs, correlation IDs, token/cost accounting, feedback bias) and log the session in `interviews.html`.
- [ ] 12.2 Instrument FastAPI, LangGraph nodes, retrieval, reranking, Gemini calls, and MCP tools in `app/observability/` with OpenTelemetry traces, metrics, `request_id`/`workflow_id` correlation, model-specific cost estimation, and payload/secret redaction; verify a slow request and injected tool failure are traceable end-to-end with zero leaked secrets.
- [ ] 12.3 Implement tenant-scoped feedback analytics (positive/negative rate, coverage, reason breakdown, version trends with sample sizes) and a reviewer root-cause classification flow (retrieval, stale data, tool failure, prompt, generation, UX); verify seeded votes match reported counts/denominators and write a short incident investigation runbook in `docs/runbook.md`.

## 13. Day 13 — Performance and Scalability

- [ ] 13.1 Complete Day 13 FDE interview grilling (async I/O, bounded concurrency, background job queues, tenant-scoped caching, TTL/invalidation, rate limiting, connection pooling, tail latency p95/p99) and log the session in `interviews.html`.
- [ ] 13.2 Add Redis via `compose.yaml` for tenant-scoped caching (strict TTL/invalidation, never un-fresh live telemetry or cross-tenant reuse) and background ingestion jobs; parallelize independent MCP read tool calls and add rate limiting and bounded concurrency.
- [ ] 13.3 Run a repeatable load test measuring before/after p50/p95/p99 latency, throughput, error rate, and cost under stated load, plus tests for cache expiry, stale data, duplicate jobs, and provider rate limits; document findings and bottleneck fixes in `docs/performance.md`.

## 14. Day 14 — GCP Deployment

- [ ] 14.1 Complete Day 14 FDE interview grilling (containers, Cloud Run session/WebSocket constraints, Cloud SQL + pgvector, Cloud Storage, Secret Manager, Terraform IaC, CI/CD, rollback, cost controls) and log the session in `interviews.html`.
- [ ] 14.2 Write `Dockerfile` for API and worker, Terraform configs in `infra/` (Cloud Run, Cloud SQL + pgvector, Cloud Storage, Secret Manager, service identities, budget alerts, scaling limits), and a CI test/deploy workflow; verify clean local container build and zero secrets in image or repo.
- [ ] 14.3 Deploy to a GCP dev environment, run DB migrations, execute cloud smoke tests (health, retrieval, tool calls, durable approval across instance restart, rollback, and test DB backup/restore), and document deployment + `terraform destroy` teardown instructions in `docs/deployment.md`.

## 15. Day 15 — Product Demo, Curated Improvement Loop, and Commercial Readiness

- [ ] 15.1 Complete Day 15 FDE interview grilling (customer discovery, quantifying ROI, cost per successful task, RAG vs. fine-tuning, offline curation/leakage prevention, production readiness gaps) and log the session in `interviews.html`.
- [ ] 15.2 Implement the offline human-reviewed improvement pipeline (`feedback -> review & redaction -> curated_examples -> conversation-split deduplicated versioned dataset -> baseline vs. candidate held-out evaluation -> human sign-off`) with zero automatic training or deployment from raw votes; verify one reviewed negative example becomes a regression case and compares baseline vs. candidate metrics.
- [ ] 15.3 Polish the minimal demo UI (`web/`) for text/voice, citations, document upload, equipment selection, approvals, history, and feedback; seed both tenants; complete the architecture diagram, evaluation scorecard report, cost-per-task model, onboarding guide, and prioritized production backlog in `docs/`; verify a fresh-session end-to-end walkthrough (including missing evidence, rejected approval, tenant isolation, trace inspection, and clean README reproducibility).

## Workflow follow-up

- Archive the change with OpenSpec once all 15 days and review checks are complete.
- Verify the archived specs and repository state.

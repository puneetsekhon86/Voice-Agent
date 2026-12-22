# Spec Delta

## Purpose

Enforces multi-tenant security boundaries, end-to-end OpenTelemetry observability with secret/PII redaction, Redis-backed tenant-scoped caching and background ingestion, rate limiting, containerized GCP Cloud Run deployment via Terraform, and a minimal demo web UI.

## ADDED Requirements

### Requirement: Strict multi-tenant authentication and isolation
The system SHALL authenticate users, derive tenant identity exclusively from verified session/token credentials, enforce role checks for sensitive actions (approvals, feedback review), and isolate documents, chunks, sessions, caches, MCP client credentials, audit logs, and usage metering per tenant.

#### Scenario: Tenant A attempts guessed-ID access to Tenant B resources
- **WHEN** a Tenant A user requests Tenant B's document ID, session ID, workflow ID, or equipment telemetry
- **THEN** the system denies access and records zero cross-tenant data leakage

### Requirement: End-to-end observability and log redaction
The system SHALL emit OpenTelemetry traces, metrics, and structured logs with correlated `request_id` and `workflow_id` across API, graph nodes, retrieval, reranking, LLM calls, and MCP tools, tracking latency percentiles, errors, token usage, and estimated cost while redacting secrets and private payloads.

#### Scenario: Slow request and failed tool call are traceable without secret leakage
- **WHEN** a request experiences slow retrieval or an injected MCP tool failure
- **THEN** an operator can locate the correlated trace, identify the slowest or failing span, reconcile token totals against provider usage, and confirm no credentials or raw private payloads appear in logs

### Requirement: Tenant-scoped caching, background ingestion, and rate limiting
The system SHALL offload document ingestion to background jobs, parallelize independent read tool calls, enforce rate limits and bounded concurrency, and use tenant-scoped Redis cache keys with explicit TTL and invalidation policies (never caching un-fresh live telemetry or sharing answers across tenants).

#### Scenario: Load test validates caching and rate limits
- **WHEN** representative concurrent requests are run before and after caching and async optimizations
- **THEN** the system enforces rate limits gracefully, isolates cache entries by tenant, and produces comparable p50/p95/p99 latency, throughput, error rate, and cost measurements

### Requirement: Containerized cloud deployment and minimal demo UI
The system SHALL package the API and worker in Docker images, provision a minimal GCP environment (Cloud Run, Cloud SQL with pgvector, Cloud Storage, Secret Manager) via Terraform with teardown instructions, and serve a minimal plain HTML/JS demo UI supporting text, voice, citations, document upload, equipment selection, approvals, and feedback.

#### Scenario: Clean cloud deployment passes end-to-end smoke test
- **WHEN** the application is deployed from a clean build to GCP Cloud Run with secrets from Secret Manager
- **THEN** health, retrieval, live tool calls, durable approval across instance restart, and rollback procedures all succeed with zero secrets embedded in the container image or repository

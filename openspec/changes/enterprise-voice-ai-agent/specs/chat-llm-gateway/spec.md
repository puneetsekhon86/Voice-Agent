# Spec Delta

## Purpose

Provides the foundational HTTP gateway for health checks, synchronous chat, and streaming chat responses with structured outputs, provider-reported token/latency metadata, and controlled error handling.

## ADDED Requirements

### Requirement: Liveness health check
The system SHALL expose a `GET /health` endpoint that reports service liveness without invoking external model providers.

#### Scenario: Service is healthy
- **WHEN** a client sends `GET /health`
- **THEN** the system returns HTTP 200 with a JSON health status payload

### Requirement: Synchronous structured chat response
The system SHALL expose `POST /chat` accepting a user prompt and returning a validated structured response containing `answer`, `citations`, `request_id`, and provider-reported usage and latency metadata when available.

#### Scenario: Valid chat request succeeds
- **WHEN** a client sends a valid JSON payload to `POST /chat`
- **THEN** the system returns HTTP 200 with a schema-valid response containing `answer`, `citations`, `request_id`, latency, and token usage from provider metadata rather than estimated counts

#### Scenario: Malformed chat input is rejected
- **WHEN** a client sends a request with missing required fields or invalid types to `POST /chat`
- **THEN** the system returns HTTP 422 with validation error details

#### Scenario: Provider timeout returns controlled error
- **WHEN** the upstream model provider exceeds the configured request timeout
- **THEN** the system aborts the call and returns a controlled non-500-stacktrace error response including `request_id`

### Requirement: Incremental streaming chat response
The system SHALL expose `POST /chat/stream` that emits incremental response chunks as they are generated and terminates cleanly with final completion metadata.

#### Scenario: Streaming response completes cleanly
- **WHEN** a client sends a valid request to `POST /chat/stream`
- **THEN** the system streams incremental output tokens until completion and closes the stream cleanly without leaking raw provider secrets in logs or payloads

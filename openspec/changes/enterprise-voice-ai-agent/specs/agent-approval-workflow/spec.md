# Spec Delta

## Purpose

Orchestrates multi-step reasoning across RAG retrieval and live MCP tools using stateful checkpointed graphs, bounded iteration limits, multi-turn session memory, and durable human-in-the-loop maintenance ticket approvals.

## ADDED Requirements

### Requirement: Stateful routing and bounded execution
The system SHALL route each user question to document retrieval, live MCP read tools, or both, combine retrieved evidence with live tool outputs, persist graph checkpoints, and terminate cleanly when a configured maximum tool-step limit is reached.

#### Scenario: Combined manual and live telemetry question
- **WHEN** a user asks whether `SH-101`'s current temperature exceeds its recommended limit
- **THEN** the agent retrieves the live temperature (`95°C`) via MCP and the manual limit (`85°C`) via RAG and returns a grounded comparison citing both sources

#### Scenario: Tool loop limit prevents runaway execution
- **WHEN** an execution reaches the configured maximum tool iteration count
- **THEN** the graph halts further tool calls and returns a controlled partial or limitation response

### Requirement: Durable human-in-the-loop ticket approval
The system SHALL pause before executing any maintenance ticket write by creating a persisted draft workflow, expose `GET /workflows/{id}`, `POST /workflows/{id}/approve`, and `POST /workflows/{id}/reject`, bind approval to the exact ticket payload and authenticated user, and execute the write only after explicit authorization.

#### Scenario: Process restarts while approval is pending
- **WHEN** the application restarts after drafting a ticket and pausing at an approval interrupt, and an authorized user calls `POST /workflows/{id}/approve` with the stable workflow ID
- **THEN** the system resumes from the persisted checkpoint, executes the ticket creation once with an idempotency key, records an audit entry, and returns the ticket receipt

#### Scenario: Payload modification invalidates prior approval
- **WHEN** a draft ticket payload changes after review or an approval request targets a mismatched payload, expired approval, or unauthorized user
- **THEN** the system rejects execution and requires fresh authorized approval

#### Scenario: Repeated approval or timeout after write never duplicates tickets
- **WHEN** an approved workflow is resumed twice or a transient network timeout occurs after the client API created the ticket
- **THEN** the system reconciles using the idempotency contract and guarantees at most one ticket is created with an auditable final status

### Requirement: Multi-turn session memory and optional specialist routing
The system SHALL persist multi-turn conversation sessions with bounded history/summarization to resolve follow-up references (such as "it" or "that unit") within tenant boundaries, and SHALL support evaluating a supervisor/specialist graph against the single-agent baseline on the same evaluation suite.

#### Scenario: Follow-up question resolves prior equipment context
- **WHEN** a user asks "What is SH-101's temperature?" followed by "Has it happened before?" in the same session, including across a process restart
- **THEN** the agent resolves "it" to `SH-101` from persisted session state and queries maintenance history for `SH-101`

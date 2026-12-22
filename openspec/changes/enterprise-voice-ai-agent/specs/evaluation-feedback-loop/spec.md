# Spec Delta

## Purpose

Provides a versioned evaluation suite combining deterministic checks with a versioned LLM-as-judge, tenant-scoped per-response user feedback collection, feedback analytics, and an offline human-reviewed curation and regression workflow.

## ADDED Requirements

### Requirement: Versioned evaluation harness and regression detection
The system SHALL maintain a versioned dataset of at least 50 test cases (covering document, live, combined, unanswerable, approval, and tenant-isolation scenarios) using fixed tool fixtures, run deterministic checks (citations, tool selection, approval, isolation) before qualitative LLM-as-judge scoring, and record model, prompt, retrieval, and dataset versions alongside per-case results.

#### Scenario: Deliberate regression is caught by evaluation suite
- **WHEN** retrieval or tool routing is deliberately degraded and the evaluation command is executed
- **THEN** the harness reports the drop in recall@5, tool accuracy, task success, groundedness, or abstention accuracy compared to the recorded baseline

#### Scenario: LLM-as-judge produces structured versioned scores
- **WHEN** the judge evaluates a response against retrieved evidence and expected facts
- **THEN** it outputs structured scores (relevance, faithfulness, completeness), rationale, and evidence IDs tagged with `judge_model` and `judge_prompt_version`, and never approves side-effect actions

### Requirement: Per-response tenant-scoped user feedback
The system SHALL persist assistant responses with version metadata and allow authenticated users to submit and update thumbs-up/down feedback (`+1`/`-1`) with an optional reason (`incorrect`, `unsupported`, `incomplete`, `slow`, `other`) and optional correction, uniquely keyed by `(response_id, user_id)` and strictly scoped by tenant.

#### Scenario: User votes and later updates their vote
- **WHEN** a user submits a thumbs-down on a response and subsequently changes it to thumbs-up
- **THEN** the system updates the existing feedback record without creating duplicate rows and persists the change across restarts

#### Scenario: Cross-tenant feedback access is denied
- **WHEN** a user in Tenant A attempts to read or submit feedback on a response belonging to Tenant B
- **THEN** the system denies the request

### Requirement: Feedback analytics and offline human-reviewed curation
The system SHALL provide tenant-scoped feedback analytics (positive/negative rates, coverage, reason breakdown, version trends, sample sizes) and an offline review workflow where authorized reviewers classify root causes and approve or reject redacted examples into a versioned held-out evaluation dataset without automatic training or deployment from raw votes.

#### Scenario: Reviewed negative example becomes a regression case
- **WHEN** an authorized reviewer inspects a thumbs-down response, redacts sensitive content, and approves it as a curated example
- **THEN** the example is added to a versioned dataset split by conversation (deduplicated to prevent leakage) and evaluated against baseline vs. candidate changes before any human release decision

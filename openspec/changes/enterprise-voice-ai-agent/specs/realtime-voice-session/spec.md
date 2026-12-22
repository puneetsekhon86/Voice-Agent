# Spec Delta

## Purpose

Enables low-latency, bidirectional real-time voice conversations over WebSocket bridged to a live multimodal audio model, with barge-in interruption, synchronized text/citations, graph-backed tool calls, and non-bypassable approval gates.

## ADDED Requirements

### Requirement: Bidirectional audio session over WebSocket
The system SHALL expose `WebSocket /voice` that streams browser microphone audio through the backend to the live audio model and streams synthesized audio back to the browser while keeping all provider credentials strictly on the backend.

#### Scenario: Spoken manual and telemetry questions return audio and citations
- **WHEN** an authenticated user speaks a manual or live telemetry question through the browser microphone
- **THEN** the backend invokes the existing agent/RAG/MCP capabilities as needed, streams audio back to the user, and displays matching text and source citations alongside speech

### Requirement: Interruption, disconnect, and error handling
The system SHALL handle user barge-in interruptions during audio playback, browser microphone denial, unexpected WebSocket disconnects, and tool timeouts gracefully without leaking orphaned sessions.

#### Scenario: User interrupts assistant playback
- **WHEN** the user begins speaking while the assistant is playing audio
- **THEN** the system stops current playback promptly and processes the new utterance cleanly

### Requirement: Spoken approval cannot bypass explicit approval gate
The system SHALL never execute a maintenance ticket write solely from spoken audio; voice requests to create a ticket MUST create a persisted approval draft requiring explicit authenticated approval.

#### Scenario: User asks aloud to create a ticket
- **WHEN** the user says "Create a maintenance ticket for SH-101" during a voice session
- **THEN** the agent drafts the ticket, announces that explicit approval is required, and surfaces the approval action in the UI without executing the write automatically

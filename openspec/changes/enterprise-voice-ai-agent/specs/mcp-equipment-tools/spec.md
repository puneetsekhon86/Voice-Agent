# Spec Delta

## Purpose

Exposes deterministic mock industrial client APIs (equipment details, live telemetry, maintenance history, active alerts, and maintenance tickets) strictly through an MCP server/client protocol boundary with application-enforced tenant identity and idempotent ticket writes.

## ADDED Requirements

### Requirement: MCP tool discovery and schema validation
The system SHALL expose an MCP server separate from the mock client APIs providing `get_equipment_details`, `get_equipment_telemetry`, `get_maintenance_history`, `get_active_alerts`, and `create_maintenance_ticket`, and validate all tool inputs and outputs against strict schemas with timeouts and controlled error handling.

#### Scenario: Client discovers tools and invokes read tools
- **WHEN** the Python MCP client connects to the MCP server
- **THEN** it discovers all five tools with their input schemas and can invoke each read tool to retrieve deterministic fixture data for the tenant's equipment

#### Scenario: Missing equipment ID or upstream API timeout
- **WHEN** a read tool is called with an unknown equipment ID or the mock client API times out
- **THEN** the MCP boundary returns a structured, controlled error without crashing the caller

### Requirement: Application-injected tenant scoping
The system SHALL inject authenticated tenant identity from the application session rather than trusting model-supplied tenant arguments, and SHALL prevent cross-tenant equipment access.

#### Scenario: Model attempts cross-tenant equipment lookup
- **WHEN** Tenant A asks for telemetry or history of Tenant B's equipment (`SH-202`)
- **THEN** the application-enforced tenant context rejects or scopes the request so Tenant B data is never returned

### Requirement: Write isolation and idempotent ticket creation
The system SHALL prevent unapproved direct execution of `create_maintenance_ticket` during read-only reasoning and SHALL require an idempotency key for ticket creation so duplicate submissions never create multiple tickets.

#### Scenario: Duplicate ticket request with same idempotency key
- **WHEN** `create_maintenance_ticket` is invoked twice with the same idempotency key after an approved workflow
- **THEN** the mock client API returns the original ticket receipt and exactly one ticket exists

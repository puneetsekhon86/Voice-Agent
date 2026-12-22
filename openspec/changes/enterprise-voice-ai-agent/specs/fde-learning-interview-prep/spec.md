# Spec Delta

## Purpose

Defines the hands-on FDE learning and coaching protocol so the user implements all application code themselves with structured guidance and hints while completing daily pre-implementation interview grilling logged in `interviews.html`.

## ADDED Requirements

### Requirement: Self-coded implementation boundary
During implementation of this project, the assistant SHALL provide architectural guidance, step-by-step instructions, hints, debugging help, and code review feedback, and SHALL NOT write or directly implement the user's application code unless the user explicitly asks for a specific snippet or exception.

#### Scenario: User begins a daily build step
- **WHEN** the user starts working on a day's task
- **THEN** the assistant supplies clear objectives, hints, and validation criteria so the user writes the Python code themselves

### Requirement: Daily pre-implementation FDE interview grilling
Before beginning each day's implementation work, the assistant SHALL conduct a focused FDE interview grilling session covering the theoretical, architectural, trade-off, and failure-mode topics relevant to that day's build.

#### Scenario: Daily grilling precedes coding
- **WHEN** the user starts a new day (Days 1–15)
- **THEN** the assistant asks targeted FDE-level interview questions on that day's concepts and evaluates the user's answers before moving to implementation instructions

### Requirement: Persistent interview log in interviews.html
The system SHALL maintain `interviews.html` at the repository root documenting every daily grilling session with the day/topic, each interview question, the user's recorded answer, a clear rating/score, and the assistant's structured feedback notes (strengths, gaps, and sharper FDE framing).

#### Scenario: Grilling session is documented
- **WHEN** the user completes answering a day's interview questions
- **THEN** `interviews.html` is updated with a clean, readable entry containing the date/day, questions, user answers, ratings, and coaching notes

## ADDED Requirements

### Requirement: Anonymous chat sessions SHALL be retained for local browsing
The system SHALL retain each Phase 3 chat session in memory for the current server lifetime, including the session identifier, user turns, assistant turns, and tool-call traces associated with each assistant turn.

#### Scenario: First message creates a retained session
- **WHEN** a client sends a Phase 3 chat request without a `sessionId`
- **THEN** the system SHALL create a new anonymous session identifier
- **AND** the system SHALL store the resulting conversation turns and tool trace under that session

#### Scenario: Follow-up message appends to retained session
- **WHEN** a client sends a Phase 3 chat request with an existing `sessionId`
- **THEN** the system SHALL append the new user turn and assistant turn to that same retained session
- **AND** the system SHALL preserve earlier turns and their tool traces

### Requirement: The system SHALL expose chat-history listing
The system SHALL provide a read API that returns available anonymous Phase 3 chat sessions for UI browsing.

#### Scenario: History list returns stored sessions
- **WHEN** the client requests the chat-history list
- **THEN** the system SHALL return stored session identifiers and summary information for each session
- **AND** the summary SHALL be sufficient for the UI to show a clickable history entry

#### Scenario: Empty history list is valid
- **WHEN** no chat sessions have been created yet
- **THEN** the system SHALL return an empty history list rather than an error

### Requirement: The system SHALL expose full conversation history for a selected session
The system SHALL provide a read API that returns the full retained conversation for a specific anonymous Phase 3 session, including stored turns and tool traces.

#### Scenario: Selected session returns full history
- **WHEN** the client requests a stored session by `sessionId`
- **THEN** the system SHALL return the full ordered conversation for that session
- **AND** the response SHALL include the most recent tool trace data needed for UI rendering

#### Scenario: Unknown session returns not found
- **WHEN** the client requests a session identifier that does not exist
- **THEN** the system SHALL return a not-found response

### Requirement: The Phase 3 UI SHALL support browsing and reopening prior conversations
The Phase 3 page SHALL render a visible history section that lets users select a stored anonymous session and inspect its prior questions, answers, and tool traces.

#### Scenario: Clicking a history entry reloads the conversation
- **WHEN** the user clicks a stored history entry in the Phase 3 page
- **THEN** the UI SHALL load and render that session's full conversation history
- **AND** the UI SHALL update the active session identifier for future follow-up questions

#### Scenario: Reopened conversation preserves trace visibility
- **WHEN** the UI renders a previously stored assistant turn
- **THEN** the user SHALL be able to inspect the associated tool trace for that conversation

### Requirement: Chat history SHALL remain anonymous and local-only for the MVP
The Phase 3 chat-history capability SHALL use anonymous session identifiers only and SHALL NOT require login, user accounts, or persistent storage outside the running server process.

#### Scenario: Anonymous browsing works without authentication
- **WHEN** a user opens the Phase 3 page and uses chat history
- **THEN** the system SHALL allow history browsing without any login or account lookup

#### Scenario: Restart clears local in-memory history
- **WHEN** the Phase 3 server restarts
- **THEN** previously retained in-memory chat sessions MAY be unavailable
- **AND** the system SHALL still start and accept new anonymous chat sessions

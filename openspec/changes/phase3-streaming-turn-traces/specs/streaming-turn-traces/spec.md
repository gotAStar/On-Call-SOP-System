## ADDED Requirements

### Requirement: Assistant turns SHALL preserve their own tool traces
The system SHALL persist each assistant response together with the `tool_trace` generated during that same turn, rather than exposing only a shared latest trace for the whole session.

#### Scenario: Assistant turn stores matching tool trace
- **WHEN** the agent completes a response for a user message
- **THEN** the resulting assistant turn SHALL retain the tool events produced during that turn
- **AND** those tool events SHALL remain associated with that assistant message in conversation history

#### Scenario: Prior turn traces remain visible after later requests
- **WHEN** the user asks a new question in the same session
- **THEN** previously completed assistant turns and their tool traces SHALL remain available in the conversation history
- **AND** they SHALL NOT be overwritten by the latest request

### Requirement: Chat history SHALL render tool traces inline with assistant turns
The Phase 3 chat UI SHALL render the tool trace directly under the corresponding assistant answer within the chat history, instead of using a single shared trace panel that is replaced on each request.

#### Scenario: Inline trace is rendered under assistant answer
- **WHEN** an assistant turn includes tool trace events
- **THEN** the frontend SHALL display those trace events directly under that assistant answer in the chat history

#### Scenario: Reopened conversation re-renders stored traces
- **WHEN** the user reloads or reopens a prior session
- **THEN** the frontend SHALL render the stored assistant turns together with their stored per-turn tool traces

### Requirement: Assistant responses SHALL stream incrementally
The system SHALL support streaming assistant output so answer text appears incrementally in the UI rather than only after the full response finishes.

#### Scenario: Assistant text streams into active turn
- **WHEN** the assistant is generating a response
- **THEN** the frontend SHALL receive incremental assistant content updates
- **AND** the visible assistant message SHALL update progressively during the same turn

### Requirement: Tool events SHALL stream in chronological order
The system SHALL stream tool call and tool result events in the same chronological order in which they occur during a turn.

#### Scenario: Tool call and result appear before answer completion
- **WHEN** the agent invokes `readFile(filename)`
- **THEN** the frontend SHALL render the tool call event immediately
- **AND** it SHALL render the corresponding tool result event before continuing later streamed answer output for that turn

#### Scenario: Turn stream preserves execution sequence
- **WHEN** a user message triggers a streamed Phase 3 response
- **THEN** the visible turn sequence SHALL preserve chronological order across user message, tool call events, tool result events, and assistant response streaming

### Requirement: Completed streamed turns SHALL persist in conversation state
Once streaming finishes, the final assistant turn SHALL be persisted together with its final content and matching tool trace so subsequent turns and history reloads can re-render the same workflow.

#### Scenario: Final streamed turn is stored after completion
- **WHEN** a streamed assistant response completes successfully
- **THEN** the system SHALL persist the final assistant message content
- **AND** it SHALL persist the tool trace generated during that turn
- **AND** later turns SHALL continue without removing the completed streamed turn from history

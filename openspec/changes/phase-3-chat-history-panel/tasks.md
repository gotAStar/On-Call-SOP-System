## 1. Agent Session History Support

- [x] 1.1 Extend the Phase 3 agent runtime to expose retained session summaries for anonymous chat history browsing
- [x] 1.2 Add an agent helper to return the full stored conversation and tool traces for a requested `sessionId`
- [x] 1.3 Keep chat-history storage anonymous and in-memory only, without adding login or persistent storage

## 2. Backend History APIs

- [x] 2.1 Add a read endpoint that lists available Phase 3 chat sessions with summary fields for the UI
- [x] 2.2 Add a read endpoint that returns the full stored conversation for a selected `sessionId`
- [x] 2.3 Preserve the existing `POST /v3/chat` behavior while reusing the same session storage for history APIs
- [x] 2.4 Return a not-found response for unknown session identifiers

## 3. Frontend History Panel

- [x] 3.1 Add a visible chat-history section to the `GET /v3` page layout
- [x] 3.2 Load session summaries from the backend and render them as clickable history entries
- [x] 3.3 Load and render the full conversation when a history entry is selected
- [x] 3.4 Set the selected history session as the active `sessionId` for follow-up questions
- [x] 3.5 Preserve tool-trace visibility when rendering previously stored assistant turns

## 4. Verification

- [x] 4.1 Add unit or integration tests for retained session creation and follow-up appends
- [x] 4.2 Add backend tests for history-list and session-detail responses
- [x] 4.3 Add tests for unknown-session handling
- [x] 4.4 Manually verify that multiple chats appear in the history panel and can be reopened
- [x] 4.5 Manually verify that reopening a prior conversation and sending a follow-up continues the same anonymous session

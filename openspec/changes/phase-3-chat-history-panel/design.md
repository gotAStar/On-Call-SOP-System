## Context

Phase 3 already keeps per-session conversation turns in memory inside the agent and returns the current session history from `POST /v3/chat`. What is missing is a user-facing way to browse past sessions, reopen one, and inspect its prior answers and tool traces from the Phase 3 page. The current backend serves only the main page and chat-submit endpoint, while the current frontend only appends the active conversation in memory on the page.

The main constraints are:
- the feature should remain anonymous and local-only,
- no login or user identity system should be introduced,
- the implementation should stay inside `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`,
- the existing chat behavior and tool-trace rendering should keep working,
- history storage can remain in memory for MVP scope.

## Goals / Non-Goals

**Goals:**
- Add backend support to list retained anonymous chat sessions.
- Add backend support to fetch the full conversation for a selected session.
- Keep storing user turns, assistant turns, and tool traces together.
- Add a simple clickable history panel in the Phase 3 UI.
- Allow a reopened session to become the active session for follow-up messages.

**Non-Goals:**
- User authentication or account binding.
- Cross-restart persistence or database storage.
- Search, filtering, tagging, or deletion of chat history.
- Multi-user isolation beyond anonymous session identifiers.

## Decisions

### 1. Keep chat history in the PhaseThreeAgent runtime
We will extend the existing in-memory session state instead of introducing a separate persistence layer. The agent already owns session turns, so keeping history in the same runtime minimizes duplication and avoids a new dependency.

Alternatives considered:
- Add a JSON file store: rejected for MVP because restart persistence is not required and file writes add complexity.
- Add a database layer: rejected because it is far heavier than the requirement.

### 2. Expose dedicated read APIs for history list and session detail
We will add lightweight GET endpoints for:
- listing sessions with summary metadata,
- fetching full conversation data for one session.

This keeps `POST /v3/chat` focused on message submission while giving the frontend an explicit way to repopulate prior conversations.

Alternatives considered:
- Reuse only `POST /v3/chat` responses and keep browser-only state: rejected because refreshing the page would lose the ability to browse retained server-side sessions.
- Return all session data from `GET /v3`: rejected because the HTML route should stay simple and separate from runtime history data.

### 3. Add session summaries alongside turn history
The UI needs something concise to render in a clickable history list. We will derive per-session summary data from the stored conversation, such as:
- `sessionId`
- first user question preview
- last assistant answer preview or last activity marker
- turn count or updated timestamp if practical

This avoids rendering the full conversation body in the sidebar.

Alternatives considered:
- Use only raw session IDs in the UI: rejected because it is not usable for browsing.

### 4. Reuse existing chat-turn and tool-trace structures
The stored history should continue to use the current `ChatTurn` and `ToolTraceEvent` shapes. This avoids schema drift between active chat responses and history retrieval.

Alternatives considered:
- Create separate DTOs for stored history: rejected because the current structures are already close to what the UI needs.

### 5. Make selected history session the active conversation
When a user clicks a prior session, the frontend should load the full conversation and set that `sessionId` as active so the next message continues the same thread.

Alternatives considered:
- Load history in read-only mode and force new chats to use a separate session: rejected because follow-up questions are a core part of the conversational behavior.

## Risks / Trade-offs

- [In-memory history is lost on restart] → Mitigation: document this as MVP scope and keep the APIs stable so persistence can be added later.
- [History list can grow without bounds during long local runs] → Mitigation: accept this for MVP and keep future pruning or caps as follow-up work.
- [Frontend complexity increases because it now manages active session selection] → Mitigation: keep the UI model simple with one active session, one history list, and one conversation pane.
- [Stored tool traces can make history payloads larger] → Mitigation: keep traces structured but only return what is already stored per turn rather than duplicating extra derived data.
- [Current code mixes UI rendering and data handling simply] → Mitigation: keep endpoints thin and centralize session-summary logic in shared backend/agent helpers.

## Migration Plan

1. Extend the agent runtime with helpers to list stored sessions and fetch a session by identifier.
2. Add backend endpoints for history listing and history detail.
3. Update the frontend page to render the history panel and load a clicked session.
4. Add tests for history creation, history retrieval, and UI/API integration expectations.
5. Verify manually by creating multiple chats, selecting an older session, and continuing that thread.

Rollback is straightforward: remove the new history endpoints and UI panel while preserving the existing `POST /v3/chat` flow.

## Open Questions

- Whether to include timestamps in the stored turn model now or defer until a later UX pass.
- Whether to cap the number of retained sessions in memory for long local runs.
- Whether the UI should show only session summaries in the sidebar or also the most recent tool-used file as a secondary hint.

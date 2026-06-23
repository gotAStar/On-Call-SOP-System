## Why

The current Phase 3 chat flow supports one active anonymous session, but it does not give users a way to browse prior conversations and reopen earlier answers with their tool traces. Because the Phase 3 UI is meant to show dialogue history, we should add a lightweight chat-history capability now so users can inspect past On-Call exchanges without adding login or account management.

## What Changes

- Add anonymous chat-session history for Phase 3 so the backend keeps prior user questions, assistant answers, and tool-call traces in memory for the server lifetime.
- Add history APIs that let the frontend list previous sessions and load a selected session's full conversation.
- Update the `GET /v3` chat page to render a clickable history panel and restore a selected conversation into the main chat view.
- Keep the feature scoped to local MVP behavior with anonymous `sessionId` values and no authentication or cross-restart persistence.

## Capabilities

### New Capabilities
- `chat-history`: Browse, reopen, and inspect prior anonymous Phase 3 chat sessions together with their stored turns and tool traces.

### Modified Capabilities
- None.

## Impact

- Affected code: `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\backend\server.py`, `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\frontend\page.py`, `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\shared\agent.py`, and Phase 3 tests.
- API impact: add read endpoints for chat-history listing and per-session conversation retrieval; extend the frontend to consume them.
- Data/state impact: retain anonymous chat history in memory for the current server process, including message turns and tool traces.
- Dependencies: no login system and no external persistence dependency are required for this MVP change.

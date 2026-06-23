## Why

The current Phase 3 chat experience does not preserve tool traces under each assistant turn and does not stream answers as they are generated. We should improve this now so every conversation turn permanently shows the user message, real-time tool activity, and the streamed assistant response in one continuous chat history.

## What Changes

- Refactor Phase 3 conversation state so each assistant turn keeps its own `tool_trace` together with the final assistant message.
- Update the Phase 3 chat UI to render tool traces directly under the corresponding assistant answer inside chat history.
- Remove the single shared latest-trace display pattern so old traces are not overwritten by new requests.
- Add streaming assistant responses so answer text appears incrementally in the UI instead of waiting for the full response.
- Stream tool call and tool result events in chronological order during a turn.
- Persist the final streamed assistant turn and its tool trace so prior turns can be re-rendered after subsequent requests.

## Capabilities

### New Capabilities
- `streaming-turn-traces`: Stream Phase 3 assistant responses while permanently preserving per-turn tool traces inside the chat history.

### Modified Capabilities
- None.

## Impact

- Affected code: `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\backend\server.py`, `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\frontend\page.py`, `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\shared\agent.py`, and Phase 3 tests.
- API impact: add or extend a streaming chat response path and change frontend response handling to consume streamed turn events.
- State impact: per-turn tool traces and streamed assistant messages must be retained together in conversation history.
- Tooling impact: `readFile(fname)` behavior remains unchanged; only rendering, persistence, and response delivery are updated.

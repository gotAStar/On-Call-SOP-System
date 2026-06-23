## Context

The current Phase 3 implementation already keeps anonymous chat turns in memory and stores a `tool_trace` on assistant turns in the agent runtime. However, the backend only returns a completed JSON response from `POST /v3/chat`, and the frontend renders tool calls in one shared “Latest Tool Trace” panel that is replaced on every new request.

That creates two user-facing problems:
- tool traces are not shown inline under the assistant answer that produced them,
- and the answer appears only after the full request finishes, instead of streaming incrementally with visible tool activity.

This change should stay inside `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3` and preserve the existing `readFile(fname)` tool behavior. The focus is on response delivery, per-turn trace persistence, and chat rendering.

## Goals / Non-Goals

**Goals:**
- Preserve a dedicated `tool_trace` for every assistant turn.
- Render tool trace events directly under the matching assistant answer within chat history.
- Keep prior turns and their traces visible after subsequent questions.
- Add streaming response delivery so assistant text appears incrementally.
- Stream tool call and tool result events in chronological order before and during answer generation.
- Persist the final assistant turn and its trace after streaming completes so history reloads can re-render the same view.

**Non-Goals:**
- Change the `readFile(fname)` tool contract or access rules.
- Redesign routing, chunking, or answer synthesis logic beyond what is needed for streaming delivery.
- Add authentication, persistence beyond in-memory session state, or cross-restart recovery.
- Introduce a separate trace-only UI pane for active requests.

## Decisions

### 1. Use a streaming event endpoint for chat turns
The backend should add a dedicated streaming chat response path instead of overloading the existing one-shot JSON behavior. A streaming endpoint can emit ordered turn events such as:
- user turn accepted,
- tool call,
- tool result,
- assistant text delta,
- final assistant turn persisted.

This matches the requirement that tool calls and assistant text become visible as they happen.

Alternatives considered:
- Polling for request progress: rejected because it complicates state coordination and delays tool-call visibility.
- Waiting for full completion and only animating client-side: rejected because it does not reflect actual tool execution order.

### 2. Stream structured events, not raw text only
The frontend needs more than assistant text deltas. It also needs real-time tool events and a final persisted turn payload. Therefore the stream should carry typed structured events rather than a plain text stream.

Recommended event types:
- `turn_started`
- `tool_call`
- `tool_result`
- `assistant_delta`
- `turn_completed`
- optional `error`

Alternatives considered:
- Stream only assistant tokens and keep tool traces on a secondary API: rejected because it breaks chronological rendering and complicates the UI.

### 3. Make assistant turns the owner of their tool traces
The conversation state should continue to model tool traces as part of the assistant turn, not as a global session-level latest trace. During streaming, the backend can accumulate tool events for the in-progress assistant turn and persist them together once the turn completes.

This keeps:
- history reload behavior stable,
- per-turn rendering natural,
- and prior traces immune to later requests.

Alternatives considered:
- Keep a session-level “latest trace” snapshot only: rejected because it causes overwrite behavior and cannot support replay per turn.

### 4. Remove the shared trace panel in favor of inline trace rendering
The frontend should render a conversation sequence where each assistant bubble may contain:
- streamed answer content,
- inline tool trace items under that answer,
- and sources once the turn completes.

This directly satisfies the requirement that prior traces remain visible in the conversation history and removes the need for a separate shared trace panel.

Alternatives considered:
- Keep both inline traces and a global trace panel: rejected because the global panel still encourages overwrite semantics and duplicates information.

### 5. Preserve the final turn after streaming completion
Streaming should not bypass the existing conversation state. The runtime should still commit:
- the user turn,
- the assistant turn content,
- and that assistant turn’s `tool_trace`
to the session history after the request finishes.

This allows:
- `/v3/history` and session reloads to re-render previous streamed turns,
- follow-up questions to continue the same session,
- and chat UI refreshes to remain consistent.

Alternatives considered:
- Store only streamed events and reconstruct turns later: rejected because the current state model is already turn-based and simpler to preserve.

## Risks / Trade-offs

- [Streaming increases backend and frontend coordination complexity] → Mitigation: use a small typed event protocol and keep turn persistence anchored to the existing session model.
- [Partially streamed turns may fail before completion] → Mitigation: emit explicit `error` or `turn_completed` semantics and persist only completed assistant turns, while still showing partial UI output if needed.
- [Tool trace ordering can drift if emitted from multiple layers] → Mitigation: stream events from the same orchestration path that already records `ToolTraceEvent` order.
- [The current simple HTTP server may require careful chunked or SSE handling] → Mitigation: choose one explicit streaming transport and keep the event format small and deterministic.
- [History payloads become larger because every assistant turn now carries visible trace data] → Mitigation: this is acceptable for MVP in-memory scope and aligns with the visibility requirement.

## Migration Plan

1. Add a streaming chat endpoint and a structured event format.
2. Extend the agent/runtime flow so tool events and assistant text can be emitted incrementally during one turn.
3. Persist the final assistant turn with its own `tool_trace`.
4. Remove the shared latest-trace panel from the frontend and render traces inline under assistant turns.
5. Update history reload behavior so previously completed turns re-render with their saved traces.
6. Add tests for event ordering, per-turn trace persistence, and frontend history rendering behavior.

Rollback is straightforward: disable the streaming endpoint, restore one-shot response handling, and revert the frontend to the previous non-streaming chat behavior.

## Open Questions

- Whether to keep the existing `POST /v3/chat` endpoint as a compatibility path or replace it entirely with a streaming-first endpoint.
- Whether the frontend should show partial assistant text if a turn errors before completion, or only show persisted completed answers.
- Whether the event transport should be server-sent events or streamed newline-delimited JSON from `fetch`.

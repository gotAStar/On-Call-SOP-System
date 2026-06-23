## 1. Turn-Scoped Trace Persistence

- [x] 1.1 Refactor Phase 3 conversation state so each assistant turn retains its own `tool_trace`
- [x] 1.2 Preserve stored per-turn traces when later turns are added to the same session
- [x] 1.3 Keep `readFile(fname)` behavior unchanged while moving trace ownership to the matching assistant turn

## 2. Streaming Backend Delivery

- [x] 2.1 Add a streaming chat response path that emits structured turn events in chronological order
- [x] 2.2 Stream `tool_call` and `tool_result` events immediately as they occur during a turn
- [x] 2.3 Stream assistant response text incrementally until completion
- [x] 2.4 Persist the final assistant turn content and its tool trace after the stream completes

## 3. Frontend Inline Trace Rendering

- [x] 3.1 Remove the single shared latest-trace panel behavior from the Phase 3 chat page
- [x] 3.2 Render each assistant turn with its own inline tool trace directly under the corresponding answer
- [x] 3.3 Preserve previously rendered messages and traces when a new question is asked
- [x] 3.4 Render streamed tool events and streamed assistant text in the active conversation turn without overwriting prior turns

## 4. History Reload And Verification

- [x] 4.1 Ensure stored sessions re-render prior assistant turns together with their matching tool traces
- [x] 4.2 Add tests for per-turn trace persistence and non-overwrite behavior across multiple turns
- [x] 4.3 Add tests for streaming event ordering across user message, tool call, tool result, and assistant response
- [x] 4.4 Manually verify that streamed answers and inline tool traces remain visible throughout the chat session after multiple requests

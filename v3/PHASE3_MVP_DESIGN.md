# Phase 3 MVP Design Doc

## 1. Goal

Build a minimal On-Call assistant Agent for the SOP corpus under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.

The phase-3 product must provide:
- A backend HTTP API for a conversational On-Call assistant.
- A frontend chat page at `GET /v3`.
- An Agent that answers user questions by grounding its responses in the SOP files.
- Visible tool-call traces during the conversation.

The implementation code for this phase should live under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.

The goal is not to build a general-purpose autonomous system. Phase 3 should be a grounded On-Call assistant that can identify the right SOP file or files, extract the relevant evidence, and return a clear operational procedure.

## 2. Scope

### In scope
- Serve a chat page at `GET /v3`.
- Implement an Agent that answers On-Call questions through dialogue.
- Use exactly one Agent tool: `readFile(fname: string) -> string`.
- Restrict file access to files under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.
- Disallow directory listing and wildcard access.
- Show the Agent's tool-call process in the UI.
- Read and use `document_metadata.json` as a routing helper.
- Parse HTML SOP files into visible text.
- Optionally pre-chunk documents offline or at startup.
- Use chunk retrieval and chunk-based file selection to decide whether to answer from one file or multiple files.
- Return grounded operational answers with clear procedures.

### Out of scope
- General-purpose browsing outside the data directory.
- Arbitrary tool use beyond `readFile`.
- Production-grade orchestration or long-running memory systems.
- Multi-agent planning.
- User auth, permissions, or tenant isolation.
- Human approval workflows.
- External SaaS retrieval systems.

## 3. Product Requirements

### Functional requirements
1. Answer user On-Call questions through a conversational interface.
2. Use the provided SOP corpus as the grounding source of truth.
3. Restrict the Agent to explicit file reads only.
4. Show the Agent's tool calls in the conversation flow.
5. Support both single-file answers and multi-file synthesized answers.
6. Preserve conversation history so follow-up questions can reuse prior context.

### Validation cases from the README
- `数据库主从延迟超过30秒怎么处理？`
  - Agent should identify and read `sop-002.html`, then provide handling steps.
- `服务 OOM 了怎么办？`
  - Agent should identify and read `sop-001.html`, then provide troubleshooting and mitigation guidance.
- `P0 故障的响应流程是什么？`
  - Agent should combine multiple SOPs and return a complete response workflow.
- `怀疑有人入侵了系统`
  - Agent should identify and read `sop-005.html`, then provide the security incident response flow.
- `推荐结果质量下降了`
  - Agent should identify and read `sop-008.html`, then provide investigation directions.

## 4. Recommended Tech Shape

The cleanest MVP shape is:

- Frontend: lightweight chat page or server-rendered chat UI.
- Backend: one HTTP service.
- Agent runtime: one orchestrator loop with a single file-reading tool.
- Data preparation: local parsing of SOP HTML plus metadata loading.
- Retrieval support: in-memory routing state and optional in-memory chunk index.
- Response generation: local LLM or configured model wrapper over grounded retrieved context.

This keeps the system small, inspectable, and aligned with the file-based tool constraint.

## 5. MVP Architecture Overview

The phase-3 MVP should be organized around six core parts:

- Backend: exposes chat APIs and owns conversation orchestration.
- Frontend: provides the chat interface and renders tool traces.
- Data layer: stores the source corpus, metadata, parsed text, and optional chunk state.
- Routing and retrieval logic: identifies relevant files and chunks.
- Agent loop: decides when to call `readFile`, consumes file contents, and prepares grounded context.
- Answer synthesis logic: transforms relevant evidence into an operational response.

```mermaid
flowchart TB
  U[User] --> B[Browser]
  B --> FE["Frontend /v3 chat UI"]
  FE --> API["Backend API"]
  API --> AG["Agent orchestrator"]
  AG --> ROUTE["Routing and chunk retrieval"]
  ROUTE --> DL["Data layer: metadata, parsed text, chunk state"]
  AG --> TOOL["readFile(fname)"]
  TOOL --> DATA["Development/data/*.html and helper files"]
  AG --> SYN["Grounded answer synthesis"]
  SYN --> RES["Chat response + tool trace"]
```

## 6. Backend

### Responsibilities
- Serve the chat page at `GET /v3`.
- Expose chat APIs for sending messages and receiving responses.
- Load the corpus-derived routing state on startup.
- Register and enforce the single Agent tool.
- Maintain per-session conversation history.
- Orchestrate routing, tool use, evidence extraction, and final answer generation.

### API surface
- `GET /v3`
  - Serves the chat page.
- `POST /v3/chat`
  - Accepts a user message and optional session identifier.
  - Runs the Agent loop.
  - Returns:
    - assistant message,
    - tool trace,
    - optional structured citations or file references.
- Optional: `GET /v3/chat/{sessionId}`
  - Returns prior conversation history for UI reloads.

### Backend design notes
- Keep route handlers thin.
- Put routing, chunk retrieval, tool-guard logic, and answer synthesis in reusable service modules.
- Enforce file-path restrictions inside the tool layer, not only in prompts.
- Keep tool traces as structured events so the frontend can render them clearly.

## 7. Frontend

### Responsibilities
- Provide a message input box.
- Render conversation history.
- Render the Agent's tool-call trace.
- Show loading, error, and empty states.

### Minimal UI
- Chat history.
- Message input.
- Send button.
- Tool trace panel or inline tool-call blocks.

### Frontend behavior
- Submit messages without full page reload.
- Append the assistant answer to the conversation history.
- Render tool calls in order, for example:
  - `readFile("document_metadata.json")`
  - `readFile("sop-002.html")`
- Preserve or reload session history when practical.

The frontend does not need advanced styling for the MVP, but it should make the tool trace easy to inspect.

## 8. Data Layer

The data layer has five parts:

- Source corpus: SOP HTML files under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
- Metadata: `document_metadata.json`.
- Parsed document state: visible text extracted from the HTML files.
- Optional chunk state: chunked document segments plus chunk metadata.
- Conversation state: message history and tool-call events per session.

### Data responsibilities
- Read the corpus files at startup or from a preprocessing step.
- Read `document_metadata.json` at startup.
- Parse visible text from each SOP HTML file.
- Join HTML documents with metadata by document id or filename.
- Optionally create chunk records offline or at startup.
- Build and keep routing and retrieval state in memory.
- Provide safe file resolution for `readFile`.

### Data model
```ts
type Document = {
  id: string;
  filename: string;
  title: string;
  html: string;
  plainText: string;
  department: string;
  keyTopics: string[];
};
```

```ts
type Chunk = {
  docId: string;
  filename: string;
  chunkId: string;
  section?: string;
  department?: string;
  keyTopics: string[];
  text: string;
  previousChunkId?: string;
  nextChunkId?: string;
};
```

```ts
type ToolTraceEvent = {
  type: "tool_call" | "tool_result";
  tool: "readFile";
  input: string;
  outputPreview?: string;
  timestamp: string;
};
```

```ts
type ChatTurn = {
  role: "user" | "assistant";
  content: string;
  toolTrace?: ToolTraceEvent[];
};
```

### Metadata usage
The metadata file `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` should be treated as a first-class routing input in phase 3.

It contributes:
- `document_id`
- `filename`
- `department`
- `key_topics`

These fields should be used to:
- help the Agent know valid filenames without listing the directory,
- improve file routing,
- improve chunk scoring,
- support multi-file synthesis,
- and keep answers grounded in the most relevant SOP scope.

## 9. Agent Logic

This is the core of phase 3.

## 9.1 Tool contract

The Agent has exactly one tool:

```ts
readFile(fname: string) -> string
```

Tool rules:
- `fname` must be a single explicit filename.
- The tool can read only files inside `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
- The tool cannot list directories.
- The tool cannot accept wildcard patterns.
- The tool may also write helper files into the data directory if the implementation later needs that capability, but the MVP can begin with read-only behavior.

## 9.2 Offline data preparation

1. Read SOP files from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
2. Read `document_metadata.json`.
3. Parse HTML into clean visible text.
4. Extract title and document id.
5. Join parsed documents with metadata.
6. Optionally split documents into chunks offline or at startup.
7. Store chunk metadata:
   - `doc_id`
   - `filename`
   - `chunk_id`
   - `section`
   - `department`
   - `key_topics`

For the MVP, startup preprocessing is sufficient because the corpus is very small.

## 9.3 Startup indexing

1. Load document metadata.
2. Load parsed document text.
3. Load chunk records if chunking is used.
4. Build in-memory routing and retrieval state.
5. Register the single tool: `readFile(fname: string) -> string`.

## 9.4 User query intake

1. Accept the user's message.
2. Attach prior conversation history if needed.
3. Normalize the query for routing and retrieval.
4. Preserve the original user phrasing for answer generation.

## 9.5 Initial routing

The Agent cannot list the directory, so it must use metadata and helper knowledge to infer likely files.

Recommended behavior:
- Read `document_metadata.json` early in the session, or preload it into the orchestration layer.
- Use query understanding plus metadata to produce a small candidate set of files or chunks.
- Keep the candidate set small to reduce noisy synthesis.

Examples:
- `数据库主从延迟超过30秒怎么处理？` -> `sop-002.html`
- `服务 OOM 了怎么办？` -> `sop-001.html`
- `怀疑有人入侵了系统` -> `sop-005.html`
- `P0 故障的响应流程是什么？` -> likely multiple files

## 9.6 Chunk retrieval

Chunk retrieval should be used to select the most relevant evidence before answer synthesis.

Recommended default:
- retrieve top-5 chunks,
- keep top-3 chunks for synthesis,
- optionally expand each retrieved chunk with `+/- 1` neighboring chunk,
- deduplicate overlapping context.

For the MVP:
- if chunk files exist, retrieve from the chunk state first,
- otherwise read the selected file and extract relevant sections in memory.

Suggested chunking behavior:
- use structure-aware HTML parsing first when possible,
- optionally apply `RecursiveCharacterTextSplitter` afterward for long sections,
- use chunk sizes around `500-800` characters with overlap around `80-120`.

## 9.7 File decision from chunks

This phase should not assume every answer comes from only one file.

Recommended decision rule:
1. Retrieve relevant chunks.
2. Group chunks by `filename`.
3. If all or most strong chunks come from one file:
   - answer from one file.
4. If strong chunks come from multiple files:
   - synthesize across the top 2 files, with a hard cap of 3 files.

Practical default:
- Retrieve top-5 chunks.
- If at least 80% of retained strong chunks come from one file, use one file.
- Otherwise use the top 2 files by chunk evidence, up to 3 files max.

This keeps the assistant grounded while still supporting broad questions such as `P0 故障的响应流程是什么？`.

## 9.8 Tool call execution

The tool-calling process should be visible and constrained.

Recommended behavior:
- Show each `readFile(...)` call in the UI.
- Read only explicit filenames.
- Prefer reading:
  - `document_metadata.json` for routing,
  - then the selected SOP file or files.
- Do not allow path traversal, wildcard patterns, or directory names.

## 9.9 Relevant section extraction

After file selection:
- extract the most relevant chunk or section from each selected file,
- prefer focused evidence over full-document summarization,
- preserve neighboring procedure context when needed.

For specific issue questions:
- usually 1 file and 2-3 chunks are enough.

For broader process questions:
- often 2-3 files and 4-5 chunks total are more appropriate.

## 9.10 Grounded answer synthesis

The final answer should be grounded in the extracted evidence and returned as a clear On-Call procedure.

Recommended answer structure:
- problem interpretation
- immediate containment
- diagnosis steps
- escalation path
- recovery steps
- verification and follow-up

The assistant should:
- avoid inventing unsupported procedures,
- prefer SOP-backed steps,
- clearly merge multi-file evidence when more than one file is used.

## 9.11 Tool trace rendering

Return the final answer together with visible tool calls.

Example trace:
- `readFile("document_metadata.json")`
- `readFile("sop-002.html")`

The trace can be shown inline with each assistant turn or in a side panel.

## 9.12 Response delivery

The backend should return:
- the assistant answer,
- the ordered tool trace,
- optional file references or evidence metadata,
- the updated conversation history or session identifier.

The frontend should render the answer and preserve the conversation for follow-up turns.

## 10. API Contract

### Required page
- `GET /v3`
  - returns the chat UI

### Recommended chat API
- `POST /v3/chat`

Suggested request body:
```json
{
  "sessionId": "optional-session-id",
  "message": "数据库主从延迟超过30秒怎么处理？"
}
```

Suggested response body:
```json
{
  "sessionId": "session-123",
  "answer": "……",
  "toolTrace": [
    { "type": "tool_call", "tool": "readFile", "input": "document_metadata.json" },
    { "type": "tool_call", "tool": "readFile", "input": "sop-002.html" }
  ],
  "sources": [
    { "filename": "sop-002.html", "docId": "sop-002" }
  ]
}
```

## 11. Retrieval and Routing Strategy

### Why this matters
The Agent cannot list the data directory. That means file discovery must come from:
- `document_metadata.json`,
- preloaded routing state,
- or previously written helper files under the data directory.

### Recommended routing approach
- Use metadata plus query understanding to produce candidate files.
- Use chunk retrieval to identify the strongest evidence.
- Decide one-file vs multi-file based on retrieved chunk distribution.

### Recommended MVP shape
- Offline or startup:
  - metadata preparation,
  - parsed text preparation,
  - optional chunk preparation
- Online:
  - route query,
  - retrieve chunks,
  - decide one-file vs multi-file,
  - call `readFile`,
  - extract evidence,
  - summarize,
  - show tool trace

## 12. Conversation State

Phase 3 should support follow-up turns.

Recommended behavior:
- store user and assistant messages per session,
- preserve recent tool traces,
- allow follow-up questions to reuse earlier topic context,
- but continue grounding each answer in retrieved file evidence.

The MVP can keep session state in memory.

## 13. Testing Strategy

### Unit tests
- HTML parsing and visible-text extraction.
- Metadata loading and document joining.
- Chunk creation and neighbor expansion.
- Routing logic from query to candidate files.
- File-decision logic from retrieved chunks.
- Tool guardrails for filename-only access.

### Integration tests
- Chat API returns a valid answer and tool trace.
- Single-file questions route to the correct SOP.
- Multi-file questions synthesize across multiple SOPs.
- Invalid filenames or traversal attempts are rejected.

### Manual validation
- Verify the README scenarios.
- Inspect that tool traces are visible in the UI.
- Inspect that answers cite the correct files and remain operationally grounded.

## 14. Risks and Mitigations

### Risk: the Agent cannot discover filenames reliably
- Mitigation:
  - treat `document_metadata.json` as a required routing helper,
  - preload metadata into the orchestration layer,
  - keep filenames explicit and stable.

### Risk: whole-file summarization is noisy
- Mitigation:
  - use chunk retrieval,
  - extract the most relevant sections,
  - expand only to nearby chunks when needed.

### Risk: multi-file synthesis becomes too broad
- Mitigation:
  - default to one file,
  - move to 2 files when chunk evidence is split,
  - hard cap at 3 files for the MVP.

### Risk: latency increases if every turn reparses raw HTML
- Mitigation:
  - preprocess parsed text at startup,
  - optionally precompute chunk files,
  - keep routing and chunk state in memory.

### Risk: the model invents procedures not supported by the SOPs
- Mitigation:
  - keep answers grounded in extracted evidence,
  - show tool traces,
  - optionally retain source file references in responses.

## 15. Future Extensions

- Stronger chunk scoring and reranking.
- Citation spans or quoted evidence per answer step.
- Dedicated helper files such as `chunk_manifest.json` or `routing_hints.json`.
- Better conversation memory for long incident threads.
- Structured action plans or checklists in the UI.
- Phase-2 retrieval reuse for improved chunk ranking.

## 16. Acceptance Summary

Phase 3 is successful when:
- the user can open `GET /v3` and ask On-Call questions,
- the Agent answers through dialogue,
- the Agent uses only `readFile(fname: string) -> string`,
- the tool-call process is visible,
- the Agent correctly reads the right SOP file for focused questions,
- the Agent combines multiple SOPs for broader workflow questions,
- and the final answer is grounded, actionable, and operationally clear.

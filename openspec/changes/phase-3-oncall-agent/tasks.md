## 1. Project Setup

- [x] 1.1 Create the phase-3 application structure under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`
- [x] 1.2 Add backend, frontend, and shared module folders for the On-Call assistant pipeline
- [x] 1.3 Configure the project to read the SOP corpus and `document_metadata.json` from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`
- [x] 1.4 Select and wire the local model/runtime dependencies needed for grounded answer generation

## 2. Data Preparation and Routing State

- [x] 2.1 Reuse or port visible-text HTML extraction for phase 3
- [x] 2.2 Load and validate `document_metadata.json` records by document id or filename
- [x] 2.3 Join each SOP document with its `department` and `key_topics` metadata
- [x] 2.4 Build parsed in-memory document records with filename, title, plain text, and metadata
- [x] 2.5 Implement optional startup chunking for SOP documents with chunk ids and neighbor links
- [x] 2.6 Build in-memory routing state that maps likely queries to candidate files or chunks

## 3. Tool Guardrails

- [x] 3.1 Implement `readFile(fname: string) -> string` for files under the data directory
- [x] 3.2 Reject directory reads, wildcard patterns, and path traversal attempts in the tool layer
- [x] 3.3 Capture structured tool-call and tool-result events for each Agent turn

## 4. Retrieval and Evidence Selection

- [x] 4.1 Implement metadata-aware initial routing from a user query to candidate files or chunks
- [x] 4.2 Implement chunk retrieval over the parsed phase-3 evidence state
- [x] 4.3 Return top-5 relevant chunks for a query
- [x] 4.4 Keep top-3 chunks for synthesis and support optional `+/- 1` neighbor expansion
- [x] 4.5 Group retrieved chunks by filename and decide one-file versus multi-file synthesis
- [x] 4.6 Cap multi-file synthesis at 3 files and deduplicate overlapping evidence

## 5. Agent Orchestration and Answer Synthesis

- [x] 5.1 Implement per-session conversation state for chat turns
- [x] 5.2 Implement the phase-3 Agent loop that plans reads, calls `readFile`, and accumulates evidence
- [x] 5.3 Ground answer generation in the selected chunk or section evidence
- [x] 5.4 Structure answers into operational steps such as containment, diagnosis, escalation, recovery, and follow-up
- [x] 5.5 Support focused single-file answers for issue-specific questions
- [x] 5.6 Support multi-file synthesized answers for broader workflow questions such as `P0` incident response

## 6. Backend API

- [x] 6.1 Implement `GET /v3` to serve the phase-3 chat page
- [x] 6.2 Implement `POST /v3/chat` to accept user messages and return assistant answers plus tool traces
- [x] 6.3 Add session creation or reuse handling for follow-up turns
- [x] 6.4 Add empty-message validation and error responses for invalid tool requests or generation failures
- [x] 6.5 Ensure startup preprocessing and model loading happen before the phase-3 chat flow serves requests

## 7. Frontend Chat Page

- [x] 7.1 Build the phase-3 chat input and conversation layout
- [x] 7.2 Connect the frontend to the phase-3 chat API
- [x] 7.3 Render assistant answers, conversation history, and loading or error states
- [x] 7.4 Render structured tool traces inline or in a dedicated panel for each assistant turn

## 8. Verification

- [x] 8.1 Add unit tests for metadata loading, parsed document joining, and optional chunk creation
- [x] 8.2 Add unit tests for filename validation and `readFile` tool restrictions
- [x] 8.3 Add unit tests for routing, chunk grouping, and one-file versus multi-file decision logic
- [x] 8.4 Add integration tests for `数据库主从延迟超过30秒怎么处理？`, `服务 OOM 了怎么办？`, and `怀疑有人入侵了系统`
- [x] 8.5 Add an integration test for `P0 故障的响应流程是什么？` that verifies multi-file synthesis behavior
- [x] 8.6 Manually verify the local `/v3` chat flow, tool trace rendering, and grounded answer behavior

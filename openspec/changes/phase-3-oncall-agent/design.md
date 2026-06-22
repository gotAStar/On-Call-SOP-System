## Context

Phase 3 introduces a conversational On-Call assistant for the SOP corpus under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`. The implementation must live under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`, expose a chat page at `GET /v3`, and answer user questions by grounding responses in the local SOP files.

Phase 1 established visible-text HTML parsing and keyword search. Phase 2 added metadata-aware retrieval and semantic ranking. Phase 3 builds on that foundation by adding an Agent loop, a single constrained file-reading tool, conversation state, and grounded answer synthesis over one or more SOP files.

The key constraint is that the Agent cannot browse the filesystem. It can only call `readFile(fname: string)` with explicit filenames under the data directory. That means routing support, metadata, and retrieval state must do most of the discovery work before the answer is generated.

## Goals / Non-Goals

**Goals:**
- Implement a phase-3 On-Call assistant under `Development\v3`.
- Serve a chat page at `GET /v3` and a chat API for message exchange.
- Enforce a single Agent tool, `readFile(fname: string) -> string`, with strict filename-only access inside the data directory.
- Use `document_metadata.json`, parsed SOP text, and optional chunk state to route questions to the right evidence.
- Support chunk-based evidence retrieval so the assistant summarizes relevant procedure sections instead of entire files.
- Support both single-file answers and multi-file synthesis for broad workflow questions.
- Render the Agent's tool-call trace together with the assistant answer.
- Keep the runtime local, inspectable, and practical for the 10-document corpus.

**Non-Goals:**
- General-purpose autonomous browsing or unrestricted file access.
- Additional tools beyond `readFile`.
- Distributed memory, vector database infrastructure, or multi-agent orchestration.
- Long-term persistence beyond simple local session state.
- Production-grade safety review or human approval workflows.

## Decisions

- Use a single phase-3 service inside `Development\v3`.
  - Rationale: the corpus is tiny, the user wants a locally runnable MVP, and a single service keeps routing, tool traces, and chat state easy to inspect.
  - Alternative considered: a separate backend plus an external agent runtime. Rejected because it adds complexity without MVP benefit.

- Keep document-side preparation offline or at startup.
  - Rationale: parsing HTML, loading metadata, and optionally chunking documents once at startup keeps query latency predictable and avoids reparsing on every chat turn.
  - Alternative considered: reading and parsing raw HTML on every request. Rejected because it adds latency and makes evidence extraction noisier.

- Treat `document_metadata.json` as a first-class routing helper.
  - Rationale: the Agent cannot list the directory, so it needs a reliable source of valid filenames, departments, and topics before it decides what to read.
  - Alternative considered: letting the model infer filenames from memory. Rejected because it is brittle and violates the grounding constraint.

- Use chunk retrieval before answer synthesis.
  - Rationale: focused chunk evidence is more reliable than summarizing full SOP files and makes multi-file synthesis easier to control.
  - Alternative considered: reading and summarizing full documents only. Rejected because it increases noise and weakens section-level grounding.

- Use a small default retrieval window: top-5 chunks, summarize top-3, with optional `+/- 1` neighbor expansion.
  - Rationale: the corpus has only 10 SOPs, so a small candidate pool is enough and keeps the final prompt focused.
  - Alternative considered: much larger chunk pools or no neighbor expansion. Rejected because larger pools add noise, while no expansion can clip procedure continuity.

- Decide one-file versus multi-file synthesis from chunk distribution.
  - Rationale: chunk evidence is a better signal than raw file scores for deciding whether a query is narrowly scoped or cross-domain.
  - Alternative considered: always using one file or always merging top files. Rejected because one-file answers can miss broad workflows, while always merging files makes focused answers noisy.

- Cap synthesized sources at 3 files.
  - Rationale: the MVP must remain readable and grounded. A hard cap prevents the assistant from over-aggregating weak evidence.
  - Alternative considered: no file cap. Rejected because it makes answers harder to verify and easier to drift.

- Enforce file restrictions in code, not only in prompts.
  - Rationale: tool safety must not depend solely on model behavior. The tool layer should reject path traversal, directory names, and wildcard patterns.
  - Alternative considered: prompt-only restriction. Rejected because it is not robust enough for an implementation constraint.

- Store tool traces as structured events and render them in the UI.
  - Rationale: structured traces are easier to test, serialize, and display consistently than free-form logs.
  - Alternative considered: injecting tool logs directly into assistant text. Rejected because it mixes explanation with telemetry and is harder to verify.

- Keep conversation state in memory for the MVP.
  - Rationale: in-memory session history is enough for local testing and avoids unnecessary persistence design.
  - Alternative considered: database-backed chat persistence. Rejected because it is outside the MVP scope.

## Risks / Trade-offs

- [The Agent may fail to discover the right file names] -> Preload and optionally read `document_metadata.json` as a required routing helper, and keep filenames explicit in the routing state.
- [Whole-file reading can add latency and noise] -> Precompute parsed text at startup and prefer chunk-level evidence before summarization.
- [Chunk scoring may miss a procedure split across sections] -> Allow `+/- 1` neighbor expansion and keep a fallback path to read the full selected file when needed.
- [Multi-file synthesis can become too broad] -> Default to one file, expand only when chunk evidence is distributed, and cap the number of files at 3.
- [Tool misuse could escape the intended data scope] -> Normalize filenames, reject traversal or wildcard patterns, and resolve paths only against the data root.
- [Conversation history can bias later turns too strongly] -> Retain session history, but continue to require fresh grounded evidence for each answer.
- [Local model or prompt behavior may still hallucinate unsupported steps] -> Keep answers tied to extracted SOP evidence and include file references or tool traces for inspection.

## Migration Plan

1. Create the phase-3 project structure under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.
2. Reuse or port visible-text parsing and metadata loading from earlier phases.
3. Add startup preprocessing for parsed documents and optional chunks.
4. Implement the constrained `readFile` tool and its validation layer.
5. Implement routing, chunk retrieval, evidence extraction, and answer synthesis.
6. Add the `/v3` UI and chat API.
7. Add tests for tool restrictions, routing behavior, single-file answers, and multi-file synthesis.
8. Run local validation against the README scenarios.

Rollback is straightforward because phase 3 lives in its own implementation folder and introduces its own route prefix. If needed, the phase-3 service can be disabled without affecting `v1` or `v2`.

## Open Questions

- Which local model wrapper should be used for the answer-synthesis step in this environment: a lightweight local model adapter, an existing runtime already available in the project, or a simple mockable abstraction first?
- Should chunk files be materialized on disk under the data area, or should the MVP keep chunk state only in memory at startup?
- Should the chat API return explicit source references in addition to tool traces for easier debugging in later iterations?

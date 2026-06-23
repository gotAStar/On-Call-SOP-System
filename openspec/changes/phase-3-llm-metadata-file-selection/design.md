## Context

The current Phase 3 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3` already follows the stricter metadata-first and file-read-first evidence path, but it still decides candidate files through hard-coded routing hints and heuristic scoring in `agent.py`. The requested change is to keep the same evidence and synthesis pipeline while replacing that static selection layer with an LLM-guided routing step that reads the metadata file first and then chooses explicit filenames to read.

This is a cross-cutting change inside the Phase 3 agent because it affects:
- startup/runtime routing behavior,
- model usage patterns,
- failure handling,
- tests for routing correctness and fallback behavior.

The design must preserve the existing safety constraints:
- no directory listing,
- no wildcard access,
- no SOP body text before explicit `readFile(filename)`,
- explicit tool traces for metadata and SOP reads.

## Goals / Non-Goals

**Goals:**
- Replace hard-coded file-selection heuristics with an LLM-driven routing decision.
- Use the content of `document_metadata.json` plus the user prompt as the routing context.
- Let the LLM choose one or more explicit filenames to read, while keeping the final read set validated against metadata.
- Preserve the existing downstream workflow after selection:
  - read chosen file(s),
  - parse visible text,
  - chunk in memory,
  - score chunks,
  - expand neighbors,
  - synthesize grounded answers.
- Preserve the current `/v3` API and UI behavior.
- Keep a deterministic fallback when LLM routing is unavailable, malformed, or invalid.

**Non-Goals:**
- Redesigning the overall Phase 3 UI.
- Changing the single-tool contract away from `readFile(fname: string)`.
- Adding directory discovery, embeddings, or vector retrieval for Phase 3 routing.
- Letting the LLM directly access SOP body text before explicit file reads.
- Expanding the read set without validation or without a practical upper bound.

## Decisions

- Add a dedicated LLM routing step after metadata read and before SOP reads.
  - Rationale: this is the narrowest change that replaces the hard-coded selection rule while preserving the compliant metadata-first workflow.
  - Alternative considered: keep heuristic routing and only let the LLM rerank afterward. Rejected because it keeps the main question-to-file mapping logic in static code.

- Pass metadata file content and the current user question to the router model as structured context.
  - Rationale: this matches the requested behavior and keeps file discovery grounded in the allowed helper file rather than SOP body text.
  - Alternative considered: pass only parsed metadata objects assembled in code. Rejected because the explicit metadata-file-first workflow is easier to reason about and debug when the actual file content is the source of context.

- Require structured router output containing explicit filenames.
  - Rationale: the agent needs deterministic parsing and validation before any `readFile(filename)` call. A small JSON schema such as `{ "files": ["sop-002.html"], "reason": "..." }` keeps the boundary crisp.
  - Alternative considered: parse free-form text for filenames. Rejected because it is brittle and harder to validate.

- Validate the LLM selection strictly against the metadata file before reading any SOP file.
  - Rationale: the model may hallucinate filenames or exceed the intended read budget. Validation keeps the system compliant and predictable.
  - Alternative considered: trust the model output directly. Rejected because it weakens the file constraint and creates unnecessary failure modes.

- Preserve a small cap on selected files, even though the LLM can choose more than one.
  - Rationale: the downstream logic currently assumes a small evidence set and the prior implementation already treated 1-3 files as the practical operating range. Keeping that cap preserves latency and answer quality.
  - Alternative considered: allow an arbitrary number of files. Rejected because it increases noise, latency, and the chance of over-broad synthesis.

- Keep a deterministic fallback router in code.
  - Rationale: local development and tests may run without live LLM routing, and the system should still work if the router call fails or returns invalid filenames.
  - Alternative considered: fail the whole request when the routing model is unavailable. Rejected because it makes the system fragile and hurts the self-check workflow.

- Reuse the existing post-read chunk scoring and answer synthesis path unchanged wherever possible.
  - Rationale: the user only asked to replace the file-selection rule, not the evidence extraction and answer generation stages.
  - Alternative considered: redesign chunk scoring around LLM selection confidence. Rejected because it expands the change surface without clear need.

## Risks / Trade-offs

- [LLM routing may return invalid or over-broad filenames] → Validate against metadata, deduplicate, cap the final selection, and fall back to deterministic routing if validation fails.
- [Routing becomes less deterministic than heuristic scoring] → Use a constrained output schema, stable system prompt, and tests for the core README-style questions.
- [Introducing a second model-driven step can increase latency] → Keep router prompts small, use metadata only, and cap file selection to a small set.
- [Fallback behavior may diverge from LLM behavior] → Treat fallback as a resilience path, not a feature-equal path, and verify the main validation cases under both modes where practical.
- [Tool traces could become misleading if routing happens outside visible reads] → Keep `readFile("document_metadata.json")` in the visible trace before router selection and continue tracing all selected SOP reads.

## Migration Plan

1. Refactor `PhaseThreeAgent` to separate routing into:
   - metadata read,
   - LLM selection,
   - validated filename set,
   - fallback heuristic selection.
2. Add a router helper that sends metadata content plus the user prompt to the model and requests structured filename output.
3. Remove or demote the current hard-coded selection rule so it becomes fallback logic rather than the primary path.
4. Keep the existing post-read parse/chunk/score/summarize flow unchanged after file selection.
5. Update tests to cover:
   - valid LLM-driven selection,
   - invalid router output handling,
   - fallback routing when LLM selection is disabled or unavailable.
6. Manually verify `/v3` still works and that the tool trace remains metadata-first and file-read-first.

Rollback is straightforward:
- revert the LLM routing helper,
- restore heuristic routing as the primary selector,
- keep the already-compliant metadata-first evidence path intact.

## Open Questions

- Should the router prompt include recent conversation history in addition to the current user prompt, or stay single-turn for predictability?
- Should router output include optional reasoning/confidence for debugging, or only filenames?
- Should the system expose in the response metadata whether file selection came from LLM routing or fallback routing?

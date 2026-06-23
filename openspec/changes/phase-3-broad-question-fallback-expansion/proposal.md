## Why

The current Phase 3 routing flow can still under-read broad incident questions when the LLM selects only one file, which weakens multi-SOP synthesis for prompts like `P0 故障的响应流程是什么？`. We need a guardrail now so broad workflow questions reliably expand to a small multi-file read set even when the primary LLM selector is too narrow.

## What Changes

- Add a broad-question routing guardrail to the Phase 3 agent in `Development\v3\shared\agent.py`.
- If `is_broad_question(question)` is true and the LLM selects only one validated file, merge in `1-2` additional fallback heuristic files before any SOP body read.
- Keep the existing metadata-first and file-read-first workflow intact:
  - read `document_metadata.json`,
  - run LLM file selection,
  - validate filenames,
  - expand broad-question read set when needed,
  - read the final explicit file set,
  - continue parse/chunk/score/summarize as before.
- Preserve the existing filename validation, tool restrictions, and maximum read cap.
- Update tests and verification to cover the new broad-question expansion behavior.

## Capabilities

### New Capabilities
- `broad-question-fallback-expansion-agent`: expand broad-question file selection with fallback heuristic files when LLM routing is too narrow

### Modified Capabilities

## Impact

- Affects the Phase 3 routing logic under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.
- Primarily changes `agent.py` route selection behavior and related tests.
- Keeps the `/v3` API and UI shape unchanged.
- Preserves all current tool constraints while improving multi-file recall for broad questions.

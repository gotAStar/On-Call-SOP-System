## Why

The current Phase 3 agent still uses hard-coded metadata scoring and rule-based file selection inside `agent.py`. That works for the demo set, but it makes routing behavior brittle and pushes question-to-file reasoning into static code instead of letting the LLM interpret the user intent against the metadata context.

## What Changes

- Replace the hard-coded metadata routing and file selection heuristics in `Development\v3\shared\agent.py` with an LLM-driven selection step.
- Keep `document_metadata.json` as the first file read and send its content plus the user question to the LLM as routing context.
- Let the LLM choose one or more explicit filenames to read, with the final read set still constrained to valid filenames from the metadata file.
- Preserve the existing strict tool constraints:
  - no directory listing,
  - no wildcard access,
  - no SOP body text before explicit `readFile(filename)` calls.
- Keep the downstream flow the same after file selection:
  - read chosen file(s),
  - parse visible text,
  - chunk in memory,
  - score chunks,
  - expand neighbor chunks,
  - synthesize grounded answers,
  - show tool traces.
- Update tests and verification so they assert LLM-guided file selection behavior and fallback behavior when LLM routing is unavailable.

## Capabilities

### New Capabilities
- `llm-metadata-file-selection-agent`: use the metadata file and user prompt as LLM context so the agent selects explicit SOP filenames before reading document body content

### Modified Capabilities

## Impact

- Affects the Phase 3 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.
- Primarily changes `agent.py` routing behavior and related test coverage.
- Keeps the `/v3` page and chat API shape stable.
- Introduces an LLM-based routing step that needs a deterministic fallback path when model access is disabled or unavailable.

## Why

The current Phase 3 multi-file answer path can retrieve relevant chunks from more than one SOP file, but the final response often looks like a stitched list of file excerpts instead of a coherent operational workflow. We should improve this now by adding an explicit mixture step for multi-file answers so users receive usable step-by-step procedures rather than loosely combined snippets.

## What Changes

- Add a post-extraction mixture step to the Phase 3 answer pipeline that activates only when more than one file is selected.
- Keep the single-file answer flow unchanged so focused troubleshooting questions continue using the existing direct answer path.
- Use the LLM in the multi-file mixture step to combine relevant chunks across files into one detailed procedural answer.
- Preserve grounding by mixing only extracted multi-file evidence rather than allowing the model to invent unsupported workflow steps.

## Capabilities

### New Capabilities
- `multi-file-mixture-synthesis`: Turn multi-file extracted chunk evidence into one coherent, detailed On-Call procedure when the selected answer sources span more than one file.

### Modified Capabilities
- None.

## Impact

- Affected code: `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\shared\agent.py` and Phase 3 tests.
- Behavior impact: only multi-file answer generation changes; single-file behavior remains as-is.
- Model usage impact: add an LLM-driven mixture step after chunk extraction for multi-file answers.
- Risk surface: answer quality and latency for multi-file questions need validation, but the feature stays scoped to already extracted grounded chunks.

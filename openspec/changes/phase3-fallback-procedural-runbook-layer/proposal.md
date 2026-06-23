## Why

The current Phase 3 fallback path can still present grounded multi-file evidence as stitched snippets instead of one usable runbook when broad questions trigger fallback behavior. We should tighten that now so fallback answers stay operationally useful without changing normal routing, file selection, or the primary multi-file synthesis path.

## What Changes

- Refactor only the fallback answer generation path for broad multi-file questions.
- Reorganize already extracted grounded evidence into operational roles such as classification, immediate action, diagnosis, escalation, recovery, verification, and follow-up.
- Merge evidence from multiple selected files into one procedural workflow, adding explicit conditional branches when files contribute different subflows.
- Remove file-by-file, retrieval-ordered, and raw chunk-style presentation from the fallback answer body.
- Keep source attribution separate from the main answer body.
- Preserve metadata-first routing, selected-file validation, explicit `readFile(...)` constraints, single-file behavior, and the normal multi-file synthesis path.

## Capabilities

### New Capabilities
- `procedural-fallback-runbook`: defines how broad multi-file fallback answers are transformed from grounded evidence into a single procedural runbook.

### Modified Capabilities
- None.

## Impact

- Affected code: `v3/shared/agent.py` and related Phase 3 tests.
- Behavior impact: only broad multi-file fallback answers change shape; normal multi-file synthesis, file selection, and single-file answers stay as they are.
- API impact: no new endpoints or tool contracts.

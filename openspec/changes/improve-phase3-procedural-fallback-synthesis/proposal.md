## Why

The current Phase 3 broad-question answer path can still return stitched snippets instead of a usable step-by-step workflow, especially when the system falls back to grounded-fallback mode. We should improve this now so broad On-Call questions still produce coherent operational procedures even when the LLM mixture path is unavailable.

## What Changes

- Add a procedural synthesis stage for broad multi-file answers that converts extracted evidence into one ordered incident-handling workflow.
- Improve grounded fallback behavior so it outputs procedural guidance instead of file-by-file chunk stitching.
- Keep single-file focused-question behavior unchanged.
- Preserve source attribution separately from the answer body and avoid exposing raw file labels inside procedural steps.
- Add verification coverage for representative broad-question fallback behavior such as `P0 故障的响应流程是什么？`.

## Capabilities

### New Capabilities
- `procedural-fallback-synthesis`: Turn broad multi-file extracted evidence into a coherent operational workflow even when the system uses fallback answer generation.

### Modified Capabilities
- None.

## Impact

- Affected code: `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\shared\agent.py` and Phase 3 tests.
- Behavior impact: broad multi-file answers, especially fallback-mode answers, become procedure-oriented instead of stitched by source file.
- Model/runtime impact: no new tool is introduced; the change stays inside answer synthesis after chunk extraction.
- Risk surface: broad-answer quality and branch handling need validation, but routing, file access constraints, metadata-first reads, and single-file answers remain unchanged.

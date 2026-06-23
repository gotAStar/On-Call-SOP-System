## Context

Phase 3 already has a normal multi-file synthesis path and a fallback path for cases where higher-fidelity synthesis is unavailable. The problem is isolated to the fallback path for broad multi-file questions: it can still expose stitched evidence in retrieval order or preserve file-oriented structure in the answer body, which makes the result feel like concatenated snippets rather than one usable incident-handling runbook.

The requested scope is intentionally narrow:
- only change fallback answer generation,
- only for broad questions that use evidence from more than one already selected file,
- leave metadata-first routing, file selection, explicit `readFile(...)` constraints, single-file behavior, and the normal multi-file synthesis path unchanged.

That means the design should operate entirely downstream of existing routing and evidence extraction. It may reorganize the evidence that is already present, but it must not influence which files are selected or read.

## Goals / Non-Goals

**Goals:**
- Convert broad multi-file fallback answers into one procedural runbook.
- Reorganize grounded evidence into operational roles such as classification, immediate action, diagnosis, escalation, recovery, verification, and follow-up.
- Merge overlapping evidence and express divergent subflows as explicit conditional branches.
- Remove file labels, retrieval ordering, and raw chunk-block formatting from the fallback answer body.
- Keep source attribution outside the main answer body.

**Non-Goals:**
- Changing the normal multi-file synthesis path when it succeeds.
- Changing routing, candidate expansion, metadata loading, or file selection behavior.
- Changing single-file answer behavior.
- Introducing new file reads, new retrieval passes, or new evidence sources during fallback synthesis.
- Reworking the broader answer architecture outside the fallback procedural layer.

## Decisions

### 1. Add a fallback-only procedural synthesis layer after evidence extraction
The fallback transformation should sit after the system has already:
- selected files,
- explicitly read them,
- built chunks,
- scored evidence,
- and assembled grounded evidence inputs.

This keeps the fallback layer inside the existing evidence boundary and ensures it cannot accidentally expand scope or violate the metadata-first explicit-read contract.

Alternatives considered:
- Re-running routing or file selection during fallback: rejected because it changes scope and violates the requested boundary.
- Changing the main evidence-building path for all answers: rejected because the user only wants the fallback path changed.

### 2. Normalize grounded evidence into role buckets before rendering
Instead of rendering fallback answers from raw evidence blocks directly, the system should first map extracted evidence into role buckets:
- `classification`
- `immediate_action`
- `diagnosis`
- `escalation`
- `recovery`
- `verification`
- `follow_up`

This provides a stable answer structure even when evidence is sparse or heterogeneous across files.

Alternatives considered:
- Directly reordering chunks without semantic bucketing: rejected because it still tends to mirror retrieval order.
- Free-form summarization with no fixed structure: rejected because the fallback path needs deterministic operational shape.

### 3. Separate shared workflow steps from branch-specific subflows
For multi-file fallback answers, some evidence applies globally while some evidence applies only to a specific diagnosis or recovery branch. The synthesis layer should:
- promote universal steps into shared buckets,
- keep divergent diagnosis/recovery steps in branch buckets,
- and render those branch buckets as explicit conditional branches under the relevant procedural section.

This creates one top-level runbook while still preserving grounded differences between files.

Alternatives considered:
- Flattening all steps into one numbered list: rejected because unrelated branch steps become misleading.
- Keeping per-file sections: rejected because it recreates the stitched-snippet problem.

### 4. Keep answer rendering source-agnostic while preserving separate attribution
The answer body should never contain scaffolding such as `文件:` or `Source file:`. Source attribution should remain in the existing separate source list rather than being embedded into the procedural instructions.

Alternatives considered:
- Inline source labels next to each step: rejected because it degrades readability and reintroduces file-oriented presentation.

### 5. Preserve existing behavior outside broad multi-file fallback
The procedural synthesis layer should activate only when:
- the system is already in fallback mode,
- the question is broad,
- and more than one file contributed evidence.

Single-file fallback stays unchanged. Successful normal multi-file synthesis stays unchanged.

Alternatives considered:
- Using the same procedural renderer for all fallback answers: rejected because the user explicitly asked to keep single-file behavior unchanged.

## Risks / Trade-offs

- [Role classification may mis-bucket some grounded evidence] -> Mitigation: keep the role taxonomy narrow and use deterministic, test-backed heuristics.
- [Branch rendering may still produce awkward flows when evidence is sparse] -> Mitigation: require a shared top-level workflow and only render branches when there is clearly divergent evidence.
- [Fallback and normal synthesis may drift stylistically] -> Mitigation: limit this change to procedural structure and keep source attribution and surrounding response contracts unchanged.
- [Future fallback enhancements could accidentally reintroduce file-by-file rendering] -> Mitigation: add tests that explicitly ban file labels and raw chunk formatting in the fallback answer body.

## Migration Plan

1. Refactor the fallback answer generation code path to add a procedural synthesis stage after grounded evidence selection.
2. Reuse already extracted evidence to populate role buckets and conditional branches.
3. Render the fallback answer body from those buckets instead of raw evidence blocks.
4. Add tests covering:
   - broad multi-file fallback rendering,
   - branch-aware procedural output,
   - omission of file labels in the answer body,
   - unchanged single-file fallback behavior,
   - unchanged normal multi-file synthesis behavior.
5. Validate locally with the existing Phase 3 test suite.

Rollback is straightforward: remove the procedural fallback rendering stage and restore the prior fallback answer rendering logic without touching routing or file-read behavior.

## Open Questions

- Whether the current role taxonomy is sufficient for all future SOP domains or if additional buckets will be needed later.
- Whether branch sections should appear only under diagnosis/recovery or also under escalation when different files define different escalation chains.
- Whether fallback rendering should eventually share any internal utilities with the normal multi-file synthesis path, while still keeping the execution paths separate.

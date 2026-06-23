## Context

The current Phase 3 agent already supports metadata-first routing, explicit file reads, chunk scoring, multi-file selection, and an LLM-backed multi-file mixture path. However, when the system falls back to `GroundedFallbackSynthesizer`, broad multi-file questions can still degrade into stitched chunk output that exposes source-file ordering instead of one usable workflow.

This is most visible for questions such as `P0 故障的响应流程是什么？`, where the agent may retrieve helpful evidence from multiple SOPs but then present:
- file labels inside the answer body,
- chunk excerpts in retrieval order,
- unrelated incident branches without clear conditional grouping,
- and weak escalation or verification ordering.

The change should stay narrow:
- keep single-file focused-question answers unchanged,
- preserve metadata-first file reading and tool constraints,
- avoid redesigning routing and file selection,
- and improve only the broad multi-file synthesis behavior, especially under fallback.

## Goals / Non-Goals

**Goals:**
- Convert broad multi-file fallback answers into coherent step-by-step procedures.
- Add a procedural synthesis stage after chunk extraction that can organize evidence into incident phases such as classification, immediate action, diagnosis, escalation, recovery, verification, and follow-up.
- Prevent the answer body from dumping file-by-file chunk blocks.
- Handle mixed incident branches by either merging shared top-level steps or making branch conditions explicit.
- Preserve separate source attribution outside the answer body.

**Non-Goals:**
- Change metadata-first routing behavior.
- Change tool access rules or add new tools.
- Redesign chunk scoring or broad-question detection.
- Change the stable single-file direct answer path.
- Introduce persistent storage, new APIs, or frontend changes.

## Decisions

### 1. Insert a procedural fallback synthesis stage after selected chunk extraction
The new behavior should run after the existing pipeline has:
- selected candidate files,
- read explicit filenames,
- parsed the chosen files,
- scored chunks,
- expanded neighbors,
- and selected the final files and evidence.

This keeps the change inside answer synthesis and avoids destabilizing routing or retrieval.

Alternatives considered:
- Redesign retrieval first: rejected because the reported issue is primarily answer organization, not candidate selection.
- Add the logic before chunk selection: rejected because the procedural synthesis should work only on already grounded evidence.

### 2. Gate the new procedural fallback behavior to broad multi-file answers
The problematic behavior appears when:
- more than one file is selected,
- the question is broad or workflow-oriented,
- and the runtime uses fallback synthesis instead of the LLM mixture path.

The implementation should therefore preserve:
- existing single-file fallback behavior,
- existing LLM-backed multi-file behavior,
- and only upgrade the fallback path for broad multi-file questions.

Alternatives considered:
- Replace all fallback answers with the new procedural formatter: rejected because it adds unnecessary formatting risk to stable focused answers.

### 3. Normalize evidence into procedural roles before composing fallback output
Rather than iterating through raw chunk blocks in retrieval order, the fallback path should map evidence into roles such as:
- incident classification,
- immediate containment,
- diagnosis,
- escalation,
- recovery,
- verification,
- follow-up.

This allows the fallback answer to:
- deduplicate repeated ideas,
- suppress raw file headers,
- separate shared workflow steps from branch-specific ones,
- and return a clear top-down operator procedure.

Alternatives considered:
- Keep raw chunk extraction and only reword the headings: rejected because it does not solve stitched ordering or branch mixing.
- Hard-code one workflow per validation case: rejected because the validation questions are references, not the design contract.

### 4. Represent cross-file divergence as explicit branches
If evidence from multiple files describes different incident branches, the fallback output should not randomly interleave them. Instead it should:
- keep a shared top-level workflow first,
- then append branch-specific substeps only when triggered by conditions supported by the evidence.

This keeps broad questions usable without pretending that different SOP branches are the same procedure.

Alternatives considered:
- Force one merged linear sequence from all chunks: rejected because it can create misleading or contradictory steps.

### 5. Keep sources separate from the answer body
The answer body should stop exposing lines such as `文件: sop-004.html` as procedural steps. Source filenames should still be returned through the existing `sources` field for grounding, debugging, and UI display.

Alternatives considered:
- Remove source attribution entirely: rejected because source visibility remains valuable and is already supported by the API.

## Risks / Trade-offs

- [Procedural grouping may still misclassify some chunks] → Mitigation: keep the grouping heuristic narrow, grounded, and covered by tests for broad-question fallback behavior.
- [Different incident branches may still require imperfect conditional wording] → Mitigation: prefer explicit branch markers over forced linear mixing when evidence clearly diverges.
- [Fallback formatting could become too rigid] → Mitigation: apply it only to broad multi-file fallback answers and keep single-file behavior unchanged.
- [Answer quality may still depend on upstream chunk quality] → Mitigation: keep this change focused on synthesis quality and treat retrieval tuning as a follow-up change if needed.

## Migration Plan

1. Add a procedural evidence preparation helper for broad multi-file fallback answers.
2. Update the fallback synthesis path to format shared workflow steps and conditional branches instead of file-by-file chunk lists.
3. Preserve the current single-file path and current `sources` contract.
4. Add tests proving:
   - stitched file labels are not surfaced in the answer body,
   - fallback broad-question answers are procedure-oriented,
   - branch-specific content is organized conditionally when needed.
5. Manually verify a representative broad question such as `P0 故障的响应流程是什么？`.

Rollback is straightforward: remove the new procedural fallback branch and return the multi-file fallback path to the previous chunk-list formatter.

## Open Questions

- Whether the broad-question check should reuse the existing `is_broad_question(...)` helper directly or add a stricter “workflow question” gate for fallback formatting.
- Whether later changes should share one intermediate procedural representation between LLM mixture mode and fallback mode.

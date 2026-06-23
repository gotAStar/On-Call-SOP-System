## Context

The current Phase 3 answer path already retrieves chunks from multiple files when a broad On-Call question needs more than one SOP. However, the final answer generation still packages evidence largely by file and can fall back to an extractive chunk-combination pattern. That produces answers that look like stitched snippets rather than one usable operational procedure.

This change should stay narrow and low-risk:
- only alter answer generation when the selected files are more than one,
- keep the single-file answer path unchanged,
- insert the new logic after chunk extraction,
- preserve grounding to the extracted chunks and existing source-file reporting.

## Goals / Non-Goals

**Goals:**
- Add a dedicated multi-file mixture step after chunk extraction.
- Trigger the mixture step only when the selected answer sources span more than one file.
- Use the LLM to turn selected multi-file chunk evidence into one coherent step-by-step procedure.
- Preserve the existing single-file answer flow and source reporting.

**Non-Goals:**
- Redesign routing or file-selection logic.
- Change the metadata-first tool-call constraints.
- Replace the single-file synthesizer path.
- Introduce new storage, APIs, or frontend behavior.

## Decisions

### 1. Insert the mixture step after chunk extraction and file decision
The best insertion point is after the system has:
- scored chunks,
- expanded neighbors,
- decided the final selected files,
- and filtered relevant evidence to that selected file set.

This keeps the new logic focused on answer quality rather than retrieval behavior.

Alternatives considered:
- Add the mixture before file decision: rejected because the selected answer sources should already be known.
- Redesign routing first: rejected because the user wants an incremental answer-logic improvement.

### 2. Gate the mixture step strictly on multi-file selection
The mixture logic should run only when `len(chosen_files) > 1`.

This preserves:
- current single-file performance,
- current single-file behavior,
- lower latency for focused questions.

Alternatives considered:
- Run mixture for every question: rejected because it would disturb the stable single-file path.

### 3. Use LLM synthesis over extracted grounded chunks
The mixture step should use the configured LLM to combine the extracted chunks into one procedural answer. The prompt should explicitly ask for:
- merged procedural steps,
- deduplication across files,
- one coherent workflow,
- no file-by-file chunk dumping.

Alternatives considered:
- Deterministic rule-only mixture: rejected for this change because the user explicitly asked for an LLM-produced organic mixture.

### 4. Preserve separate source attribution
The procedural answer body should be mixed and coherent, but `sources` should remain the selected files already chosen by the pipeline.

Alternatives considered:
- Merge sources into the answer body only: rejected because explicit source reporting is still useful for grounding and debugging.

## Risks / Trade-offs

- [Multi-file answer latency increases] → Mitigation: trigger the new LLM mixture only for multi-file answers.
- [Mixed answer may still drift from evidence] → Mitigation: constrain the mixture prompt to extracted chunks only and keep `sources` unchanged.
- [Current fallback path remains less capable when no LLM is available] → Mitigation: scope this change around the LLM mixture path and preserve existing fallback behavior for now.
- [Broad multi-file questions may still select imperfect chunks] → Mitigation: keep this change focused on synthesis quality and treat retrieval tuning as separate follow-up work.

## Migration Plan

1. Add a helper that prepares filtered multi-file chunk evidence after file decision.
2. Add an LLM-driven mixture synthesizer or mixture helper in the Phase 3 agent runtime.
3. Branch the answer path:
   - single-file: existing behavior
   - multi-file: mixture step then final answer
4. Add tests for:
   - mixture trigger on multi-file answers,
   - no trigger on single-file answers,
   - coherent source preservation.
5. Manually verify a representative broad multi-file question such as `P0 故障的响应流程是什么？`.

Rollback is straightforward: remove the multi-file branch and route all answers back through the prior synthesizer path.

## Open Questions

- Whether the mixture step should directly return the final answer text or produce intermediate mixed evidence that then goes through the existing answer synthesizer.
- Whether a separate fallback mixture path is needed later when the LLM is unavailable.

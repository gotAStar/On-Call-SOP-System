## Context

The current Phase 3 implementation in `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3` uses metadata-first LLM file selection with deterministic fallback routing. That solved the hard-coded-only selection problem, but it still leaves a gap for broad incident workflow questions: if the LLM selects only one file, the downstream pipeline can only read and synthesize from that one file, even when the question likely needs multi-SOP grounding.

This change does not alter the compliant file-read-first evidence path. Instead, it adds a narrow routing guardrail between validated LLM selection and SOP body reads:
- detect broad questions with the existing `is_broad_question(question)` logic,
- if the LLM selected only one validated file,
- expand the final read set with `1-2` additional heuristic fallback files before any SOP body read.

## Goals / Non-Goals

**Goals:**
- Preserve LLM routing as the primary file-selection mechanism.
- Add a guardrail so broad questions do not collapse to a single-file read set when fallback metadata routing indicates additional relevant files.
- Keep all added files explicit, metadata-validated, and within the existing bounded maximum.
- Preserve the current metadata-first tool trace and post-read parse/chunk/score/summarize flow.
- Improve multi-file recall for broad questions such as incident-process and cross-team workflow prompts.

**Non-Goals:**
- Replacing the LLM router with heuristic routing.
- Changing the answer synthesis stage or chunk-scoring logic.
- Expanding the read set for narrow questions.
- Increasing the overall maximum file-read cap beyond the existing bounded limit.
- Introducing new tools, embeddings, or vector retrieval.

## Decisions

- Apply the guardrail only after LLM selection has already produced validated filenames.
  - Rationale: this preserves the current architecture where LLM routing remains primary, while the guardrail only corrects under-selection for broad questions.
  - Alternative considered: bypass the LLM for all broad questions and use heuristics first. Rejected because it weakens the intended metadata-plus-LLM routing design.

- Trigger expansion only when `is_broad_question(question)` is true and the validated LLM selection size is exactly one.
  - Rationale: this makes the rule targeted and predictable. Narrow questions should remain single-file when possible.
  - Alternative considered: expand whenever the LLM selects fewer than three files. Rejected because it would over-read for many focused questions.

- Source additional files from the existing deterministic fallback metadata router.
  - Rationale: the fallback router already produces a compliant, metadata-based candidate set, so it is the safest place to pull additional files from without reading SOP body text.
  - Alternative considered: ask the LLM a second time for more files. Rejected because it adds extra latency and variability without improving safety.

- Merge only files not already selected by the LLM and keep the existing maximum read cap.
  - Rationale: this preserves bounded latency and avoids duplicate reads.
  - Alternative considered: always append the top two heuristic files even if they overlap with the LLM selection. Rejected because it is wasteful and can crowd out better candidates.

- Preserve trace semantics by showing only actual file reads, not abstract routing decisions.
  - Rationale: the visible contract is still metadata read first, then explicit selected SOP reads. The guardrail changes which files get read, not how reads are represented.
  - Alternative considered: expose a routing-decision trace event. Rejected for now because it changes the UI contract and is not required for this fix.

## Risks / Trade-offs

- [Heuristic expansion may add a slightly noisy extra file] → Limit expansion to `1-2` files and only for broad questions where under-recall is the bigger failure mode.
- [Broad-question detection may still miss some workflow prompts] → Reuse the current `is_broad_question` function first, then refine its triggers only if validation reveals gaps.
- [The fallback router may bias toward the same departments repeatedly] → Preserve LLM routing as primary and only use fallback results as supplemental candidates.
- [More files can increase latency slightly] → Keep the existing maximum file cap and only expand from `1` to a small multi-file set when the question is broad.

## Migration Plan

1. Refactor Phase 3 route selection so it can inspect:
   - the validated LLM-selected filenames,
   - the broad-question flag,
   - the fallback metadata candidate set.
2. Add a merge step that supplements the single-file LLM selection with `1-2` fallback files when the question is broad.
3. Keep filename validation, deduplication, and max-file capping unchanged.
4. Reuse the final merged route selection for the existing SOP read and evidence pipeline.
5. Add tests for:
   - broad question + one-file LLM selection → expanded multi-file read set,
   - narrow question + one-file LLM selection → no expansion,
   - no duplicate filenames after merge,
   - unchanged metadata-first tool trace ordering.
6. Re-run local `/v3` manual verification.

Rollback is straightforward:
- remove the broad-question merge step,
- revert to the current validated LLM selection behavior,
- keep the rest of the LLM routing implementation unchanged.

## Open Questions

- Should the fallback expansion always target at least two total files for broad questions, or only expand when fallback routing actually has a confident second candidate?
- Should the agent expose whether extra files came from LLM routing or heuristic expansion in response metadata for debugging?

## 1. Broad-Question Routing Guardrail

- [x] 1.1 Refactor the Phase 3 route-selection path to inspect broad-question status after validated LLM file selection
- [x] 1.2 Detect the specific guardrail trigger: `is_broad_question(question)` and exactly one validated LLM-selected file
- [x] 1.3 Fetch fallback metadata-routing candidates without reading any SOP body text
- [x] 1.4 Merge `1-2` additional fallback files into the final route selection only when the guardrail trigger is active

## 2. Validation and Read-Set Safety

- [x] 2.1 Preserve filename validation for all guardrail-added files against `document_metadata.json`
- [x] 2.2 Preserve deduplication between LLM-selected and fallback-added files
- [x] 2.3 Preserve the existing maximum file-read cap after guardrail expansion
- [x] 2.4 Keep the final SOP read set explicit and determined before any SOP body read

## 3. Downstream Flow Preservation

- [x] 3.1 Reuse the merged final route selection in the existing SOP read path
- [x] 3.2 Preserve the current post-read parse, chunk, scoring, and answer-synthesis flow unchanged
- [x] 3.3 Preserve metadata-first tool trace ordering after guardrail expansion

## 4. Verification

- [x] 4.1 Add unit tests for broad-question one-file LLM selection expanding to multiple files
- [x] 4.2 Add unit tests confirming narrow one-file LLM selection does not expand
- [x] 4.3 Add unit tests confirming no duplicate files appear after guardrail merging
- [x] 4.4 Add integration coverage for a representative broad workflow question such as `P0 故障的响应流程是什么？`
- [x] 4.5 Manually verify `/v3` locally and confirm the tool trace still begins with `readFile("document_metadata.json")`

## 1. Procedural Fallback Branch

- [x] 1.1 Add a dedicated procedural fallback branch for broad multi-file answers after chunk extraction and file selection
- [x] 1.2 Keep the existing single-file focused-answer behavior unchanged
- [x] 1.3 Reuse only selected grounded evidence when preparing fallback procedural input

## 2. Procedural Evidence Organization

- [x] 2.1 Add a helper that reorganizes extracted evidence into operational roles such as classification, immediate action, diagnosis, escalation, recovery, verification, and follow-up
- [x] 2.2 Prevent fallback answers from exposing file-by-file labels or raw chunk blocks in the main procedure body
- [x] 2.3 Add conditional branch handling when multiple files contribute different incident subflows

## 3. Fallback Answer Generation

- [x] 3.1 Update grounded fallback synthesis to output one coherent step-by-step workflow instead of stitched snippets
- [x] 3.2 Keep source attribution separate from the procedural answer body
- [x] 3.3 Preserve metadata-first reads and existing tool constraints while changing only synthesis behavior

## 4. Verification

- [x] 4.1 Add tests confirming broad multi-file fallback answers are procedure-oriented rather than retrieval-ordered
- [x] 4.2 Add tests confirming fallback answer bodies do not include file-label steps such as `文件: ...`
- [x] 4.3 Add tests confirming divergent multi-file evidence is expressed as shared workflow plus conditional branches when needed
- [x] 4.4 Manually verify representative broad-question behavior, including `P0 故障的响应流程是什么？`, and confirm `sources` remain separate from the answer body

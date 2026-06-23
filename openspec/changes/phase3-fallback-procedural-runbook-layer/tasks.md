## 1. Fallback Procedural Synthesis

- [x] 1.1 Isolate the broad multi-file fallback answer generation branch from the existing single-file fallback and normal multi-file synthesis paths
- [x] 1.2 Add a procedural synthesis stage that maps already extracted grounded evidence into operational roles: classification, immediate_action, diagnosis, escalation, recovery, verification, and follow_up
- [x] 1.3 Separate shared workflow steps from branch-specific multi-file subflows and carry branch data forward for rendering

## 2. Procedural Rendering

- [x] 2.1 Render broad multi-file fallback answers as one ordered operational workflow instead of retrieval-ordered or file-by-file output
- [x] 2.2 Add explicit conditional branch rendering when different selected files contribute different diagnosis or recovery subflows
- [x] 2.3 Remove file labels, source labels, and raw chunk-block formatting from the fallback answer body while leaving separate source attribution unchanged

## 3. Behavior Guardrails

- [x] 3.1 Preserve the rule that fallback procedural synthesis uses only already selected grounded evidence and does not re-route or read additional files
- [x] 3.2 Keep metadata-first routing, file selection, and explicit `readFile(...)` behavior unchanged
- [x] 3.3 Keep single-file fallback behavior and the normal multi-file synthesis path unchanged

## 4. Verification

- [x] 4.1 Add tests confirming broad multi-file fallback answers are procedural runbooks rather than stitched file-ordered snippets
- [x] 4.2 Add tests confirming fallback answer bodies omit `文件:`, `Source file:`, and raw chunk-style formatting
- [x] 4.3 Add tests confirming divergent grounded evidence is rendered with conditional branches
- [x] 4.4 Add tests confirming single-file fallback and successful normal multi-file synthesis behavior remain unchanged

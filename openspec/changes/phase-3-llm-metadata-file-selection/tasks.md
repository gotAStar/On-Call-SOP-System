## 1. Routing Refactor

- [x] 1.1 Extract the current hard-coded file-selection logic in `Development\v3\shared\agent.py` behind a fallback routing helper
- [x] 1.2 Add a dedicated LLM routing helper that accepts metadata content and the current user prompt as input
- [x] 1.3 Define and enforce a structured router output format for explicit filename selection
- [x] 1.4 Keep `readFile("document_metadata.json")` as the first visible read in the routing flow

## 2. Selection Validation and Fallback

- [x] 2.1 Validate router-selected filenames against the metadata file before any SOP body read
- [x] 2.2 Reject directory names, wildcard patterns, traversal strings, and unknown filenames from router output
- [x] 2.3 Deduplicate router-selected filenames and preserve the existing bounded maximum read set
- [x] 2.4 Fall back to deterministic metadata-based selection when the routing model is unavailable, malformed, or returns no usable files

## 3. Post-Selection Evidence Flow

- [x] 3.1 Keep the selected-file read path explicit so SOP body text is only accessed after validated file selection
- [x] 3.2 Preserve the existing post-read HTML parsing and text normalization flow
- [x] 3.3 Preserve in-memory chunk generation, chunk scoring, and optional neighbor expansion after file reads
- [x] 3.4 Preserve grounded answer synthesis from post-read evidence only
- [x] 3.5 Preserve metadata-first and SOP-read tool trace ordering in the final response

## 4. Phase 3 Integration

- [x] 4.1 Keep the existing `/v3` page and `/v3/chat` API contract compatible with the new routing path
- [x] 4.2 Preserve the current default Phase 3 model wiring while adding the LLM routing step
- [x] 4.3 Ensure the agent can still answer focused single-file questions and broader multi-file questions within the same downstream pipeline

## 5. Verification

- [x] 5.1 Add unit tests for valid structured LLM routing output and filename validation
- [x] 5.2 Add unit tests for router fallback behavior when model routing is disabled, malformed, or unavailable
- [x] 5.3 Add unit tests that confirm SOP body text is still not read before validated file selection
- [x] 5.4 Add integration coverage for representative focused questions that should route to one validated SOP file
- [x] 5.5 Add integration coverage for broader questions that should route to multiple validated SOP files
- [x] 5.6 Manually verify `/v3` locally and confirm the tool trace still begins with `readFile("document_metadata.json")`

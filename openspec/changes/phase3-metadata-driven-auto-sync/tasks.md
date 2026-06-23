## 1. Metadata Synchronization

- [x] 1.1 Add a startup synchronization step that compares SOP HTML files in `Development/data` against `document_metadata.json`
- [x] 1.2 Detect newly added SOP files and prepare metadata updates before the service begins serving requests
- [x] 1.3 Persist synchronized metadata back to `document_metadata.json`

## 2. Automatic Metadata Generation

- [x] 2.1 Parse newly discovered SOP HTML files to extract title and visible text
- [x] 2.2 Generate stable metadata entries including `document_id`, `filename`, inferred department, and inferred key topics
- [x] 2.3 Refresh existing metadata entries when regenerated values have changed

## 3. Metadata-Driven Runtime Routing

- [x] 3.1 Remove hard-coded SOP ids, fixed routing hints, document-specific boosts, and corpus-size assumptions from Phase 3 routing logic
- [x] 3.2 Load synchronized metadata as the only routing source of truth at question time
- [x] 3.3 Route by passing synchronized metadata plus the user question to the LLM router and validating returned filenames against metadata

## 4. Explicit File-Read Evidence Flow

- [x] 4.1 Preserve the rule that SOP body content is not accessed during question answering before an explicit `readFile(filename)` call
- [x] 4.2 Ensure chunking, evidence extraction, and answer synthesis run only after selected files have been explicitly read
- [x] 4.3 Keep filename validation, no-directory-listing, and no-wildcard tool constraints unchanged

## 5. Verification

- [x] 5.1 Add tests for startup discovery of newly added SOP files and metadata-file persistence
- [x] 5.2 Add tests confirming runtime routing no longer depends on hard-coded corpus assumptions
- [x] 5.3 Add tests confirming question-time SOP content is not used before explicit `readFile(...)` calls
- [x] 5.4 Manually verify that adding a new SOP file to the data directory allows the system to generate metadata, update `document_metadata.json`, and route questions to the new file without code changes

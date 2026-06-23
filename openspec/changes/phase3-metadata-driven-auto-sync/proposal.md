## Why

The current Phase 3 agent is still partly shaped around the current SOP set through hard-coded routing hints, document-specific boosts, and assumptions about the existing files. We should replace that now so reviewers can add new SOP files to the data directory and the system will automatically discover them, generate metadata, synchronize the metadata index, and route to them without any code change.

## What Changes

- Remove routing logic that depends on hard-coded SOP ids, fixed routing hints, document-specific boosts, or assumptions about the current SOP corpus.
- Treat `document_metadata.json` as the routing source of truth for valid filenames and file-level routing context.
- Add a startup metadata synchronization step that verifies metadata matches the contents of the data directory before serving requests.
- When new SOP files are detected, automatically parse the HTML, extract visible text and title, infer department and key topics, generate or update the metadata entry, and persist the updated metadata file.
- Keep question-answering aligned with the metadata-first file-read contract:
  - load synchronized metadata,
  - give metadata plus the user question to the LLM router,
  - validate chosen filenames against metadata,
  - call `readFile(filename)` only for selected files,
  - and perform chunking, evidence extraction, and answer synthesis only after those files have been explicitly read.
- Preserve the current tool constraints:
  - no directory listing,
  - no wildcard access,
  - only `readFile(fname)` may access SOP content during question answering.

## Capabilities

### New Capabilities
- `metadata-driven-auto-sync-agent`: automatically synchronize `document_metadata.json` with the SOP directory and use the synchronized metadata as the only routing source of truth for Phase 3.

### Modified Capabilities
- None.

## Impact

- Affected code: `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3\shared\agent.py` and related Phase 3 tests.
- Behavior impact: startup metadata preparation becomes automatic and routing becomes corpus-driven instead of code-driven.
- Data impact: `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` may be updated automatically when new SOP files are added.
- Risk surface: metadata inference quality and startup synchronization need validation, but the question-answering flow remains constrained to metadata-first explicit file reads.

## Why

The current Phase 3 implementation is operationally useful, but its workflow is looser than the intended constraint that the Agent should discover files from metadata and then read only explicit filenames. We need this change now so the On-Call assistant follows a stricter metadata-first, file-read-first workflow that matches the rule that the Agent cannot list directories, cannot use wildcards, and should not have preloaded corpus text or precomputed chunks available before `readFile(...)`.

## What Changes

- Refactor the Phase 3 workflow under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3` to use `document_metadata.json` as the only startup routing helper for document discovery.
- Remove preloaded full-corpus SOP text and precomputed chunk access from the Agent-side workflow.
- Change candidate selection to:
  - read metadata first,
  - infer likely filenames,
  - choose 1 file by default and 2-3 files only for broad questions such as `P0`.
- Change evidence extraction to:
  - call `readFile(filename)` only for the chosen file or files,
  - parse returned HTML into visible text,
  - normalize text,
  - generate chunks in memory only after the file has been read,
  - score chunks within the read file contents,
  - optionally expand neighboring chunks,
  - synthesize the answer from those grounded chunks.
- Tighten tests and verification so the answer path depends on explicit file reads rather than preloaded corpus content.

## Capabilities

### New Capabilities
- `metadata-first-file-read-agent`: Strict Phase 3 workflow that routes via metadata first, reads only explicit filenames before seeing document content, chunks only after file reads, and synthesizes answers from post-read grounded evidence.

### Modified Capabilities

## Impact

- Affects the Phase 3 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.
- Changes the internal Agent workflow and evidence pipeline without requiring a new route prefix.
- Uses `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` as the only startup routing helper for file discovery.
- Removes startup dependency on preloaded SOP full text and corpus-wide precomputed chunk state in the Agent path.
- Requires updated tests for strict file-read compliance and grounded evidence flow.

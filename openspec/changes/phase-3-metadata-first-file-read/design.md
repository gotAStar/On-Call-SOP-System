## Context

The current Phase 3 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3` already exposes a working `/v3` On-Call assistant, but its internal evidence flow is more permissive than the intended constraint. In particular, the stricter reading of the requirement is that the Agent should not have preloaded SOP full text or corpus-wide precomputed chunk text before it explicitly calls `readFile(filename)`.

This change keeps the same Phase 3 product surface, but refactors the workflow so the Agent discovers candidate files from `document_metadata.json`, reads only explicit filenames, then parses and chunks only those read files in memory before answer synthesis.

The constraint matters because the requirement is about how the Agent obtains evidence, not only about what tool trace is shown to the user. A compliant implementation must make the post-read content path the real source of grounded evidence.

## Goals / Non-Goals

**Goals:**
- Refactor the existing `Development\v3` workflow to be metadata-first and file-read-first.
- Ensure the Agent uses metadata to infer likely filenames before reading SOP body content.
- Remove preloaded SOP full text and precomputed corpus chunk text from the Agent evidence path.
- Parse HTML and chunk only after reading selected files with `readFile(filename)`.
- Keep one-file answers as the default and allow 2-3 files only for broad questions such as `P0`.
- Preserve visible tool traces and grounded answer synthesis.
- Keep the current `/v3` UI and API shape stable where possible.

**Non-Goals:**
- Redesigning the entire Phase 3 UI or route structure.
- Adding new tools beyond `readFile`.
- Introducing a vector database, external retrieval service, or corpus-wide precomputed semantic state for the Agent.
- Expanding the assistant into a general autonomous workflow system.

## Decisions

- Load only metadata and non-body routing helpers at startup.
  - Rationale: metadata is allowed as a discovery helper and does not expose SOP body content before explicit file reads.
  - Alternative considered: preloading all parsed document text at startup. Rejected because it violates the stricter interpretation of the file-read constraint.

- Remove corpus-wide precomputed chunk state from the Agent evidence path.
  - Rationale: precomputed chunk text is effectively preloaded document content, which defeats the intended read-after-select workflow.
  - Alternative considered: keep global chunk text but hide it from tool traces. Rejected because it changes only the appearance, not the actual evidence path.

- Route from metadata first, then read only the chosen files.
  - Rationale: this matches the intended workflow exactly and keeps file discovery grounded in explicit filenames.
  - Alternative considered: first-stage retrieval from full parsed corpus text. Rejected because it uses document content before `readFile`.

- Use 1 selected file by default and 2-3 files only for broad questions.
  - Rationale: most questions in this dataset map cleanly to one SOP, while broad incident-process questions need limited multi-file synthesis.
  - Alternative considered: always read multiple files. Rejected because it increases noise and weakens explainability.

- Parse HTML and build chunks only after `readFile(filename)` returns.
  - Rationale: the returned file content becomes the true source of evidence for chunk scoring and answer synthesis.
  - Alternative considered: storing pre-parsed text by file in startup state. Rejected because it still exposes body content before the read.

- Keep chunking in memory and per request for the selected files only.
  - Rationale: the corpus is tiny, so the extra latency is acceptable and the compliance gain is more important than startup optimization.
  - Alternative considered: writing chunk artifacts to disk for all SOPs. Rejected because it recreates a precomputed content layer that conflicts with the intended workflow.

- Preserve the existing tool restriction layer and strengthen tests around evidence provenance.
  - Rationale: the current filename validation is useful, but the real compliance issue is evidence provenance, so tests must assert that answer generation depends on post-read content.
  - Alternative considered: only documenting the stricter workflow without test changes. Rejected because regressions would be easy to reintroduce.

## Risks / Trade-offs

- [Per-request parsing and chunking add latency] → Limit the read set to 1 file by default, cap broad questions at 3 files, and keep chunk windows small.
- [Metadata-only routing can be less accurate than preloaded full-corpus retrieval] → Enrich metadata with stable department/topic aliases, and allow broad questions to read 2-3 files when needed.
- [Broad questions may require a second read step after the first file is insufficient] → Permit multi-file routing for explicit broad intents such as `P0`, `流程`, `响应`, and `联动`.
- [Compliance refactor may reduce some answer quality compared with full-corpus preloading] → Treat strict evidence provenance as the higher priority and improve metadata routing quality rather than reintroducing preloaded body content.
- [Existing tests may still pass while the wrong evidence path remains in place] → Add tests that specifically fail if startup Agent state contains SOP body text or global chunk text.

## Migration Plan

1. Refactor the Phase 3 startup path so it loads metadata and non-body routing helpers only.
2. Remove preloaded SOP parsed-text and corpus-wide chunk state from the Agent evidence workflow.
3. Update routing logic to infer filenames from metadata first.
4. Update the answer path to call `readFile(filename)` before any HTML parsing or chunk generation.
5. Build chunks transiently in memory from the returned file contents only.
6. Update multi-file logic so broad questions can read 2-3 files while narrow questions remain single-file.
7. Add tests for strict workflow compliance, evidence provenance, and file-read traces.
8. Re-run local manual verification for `/v3`.

Rollback remains straightforward because the change stays within `Development\v3`. If needed, the stricter workflow refactor can be reverted without affecting the Phase 1 or Phase 2 implementations.

## Open Questions

- Should the metadata file itself be expanded with additional non-body aliases to improve routing recall without violating the file-read constraint?
- For broad questions, should the workflow read all selected files immediately, or read one first and expand only if the first file is insufficient?
- Should the UI eventually show source chunk identifiers in addition to file-level tool traces for easier debugging?

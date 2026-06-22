## Why

We need a phase-1 search experience for the On-Call SOP corpus so users can quickly find operational guidance by keyword. This is the foundation for later semantic search and agent workflows, and it must be implemented first so the corpus and API shape are stable.

## What Changes

- Add a backend HTTP API for ingesting SOP HTML documents and keyword search.
- Add a frontend search page that queries the backend and displays results.
- Add a data layer based on the copied SOP HTML corpus in `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.
- Add keyword indexing over visible HTML text only, excluding script content.
- Add exact literal search handling for punctuation and symbol queries such as `&`.
- Add result ranking and snippet generation for matched documents.

## Capabilities

### New Capabilities
- `keyword-search`: Keyword-based SOP document search over the phase-1 corpus, including document ingestion, query execution, ranking, and snippet generation.

### Modified Capabilities
- 

## Impact

- Affects the phase-1 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v1`.
- Introduces a search API at `/v1/search` and document ingestion at `/v1/documents`.
- Requires the HTML corpus to be copied into `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.
- Adds an inverted-index search layer and a minimal frontend search interface.

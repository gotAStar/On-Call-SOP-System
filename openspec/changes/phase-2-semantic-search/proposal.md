## Why

Phase 1 keyword search is useful for exact terms, but phase 2 needs to retrieve the right SOPs when users describe incidents in different words. We need semantic search now so the On-Call assistant can bridge user phrasing, technical jargon, and structured SOP metadata before phase 3 builds on top of the retrieval layer.

## What Changes

- Add a phase-2 semantic search experience under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v2`.
- Add a backend API at `GET /v2/search?q=...` and a search page at `GET /v2`.
- Add a hybrid retrieval pipeline that runs BM25 and embedding retrieval in parallel.
- Add Reciprocal Rank Fusion (RRF) to merge lexical and semantic candidates.
- Add cross-encoder reranking over merged candidates before returning final results.
- Add support for `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` as a first-class retrieval and ranking input.
- Add tests for semantic ranking behavior and local end-to-end verification.

## Capabilities

### New Capabilities
- `semantic-search`: Hybrid semantic SOP search that combines visible document content, metadata, lexical retrieval, embedding retrieval, fusion, reranking, and a phase-2 search UI.

### Modified Capabilities

## Impact

- Affects the phase-2 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v2`.
- Introduces a new search API at `/v2/search` and a search page at `/v2`.
- Uses the shared corpus in `F:\USC\2026Summer\Intern_China\MoonShot\Development\data` plus `document_metadata.json`.
- Adds local embedding and reranking model dependencies or equivalent runtime assets.
- Reuses and extends the document parsing, snippet generation, and search orchestration patterns established in phase 1.

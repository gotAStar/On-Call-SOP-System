## 1. Project Setup

- [ ] 1.1 Create the phase-1 application structure under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v1`
- [ ] 1.2 Add backend, frontend, and shared module folders
- [ ] 1.3 Configure the project to read the SOP corpus from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`

## 2. Data Ingestion and Indexing

- [ ] 2.1 Implement HTML parsing and visible-text extraction
- [ ] 2.2 Exclude script, style, and noscript content from indexing
- [ ] 2.3 Implement HTML entity decoding and text normalization
- [ ] 2.4 Build the in-memory inverted index from the copied corpus at startup
- [ ] 2.5 Support document upsert through the ingestion API

## 3. Keyword Search Logic

- [ ] 3.1 Implement query normalization and tokenization
- [ ] 3.2 Implement keyword candidate lookup from the inverted index
- [ ] 3.3 Add literal substring fallback for symbol-only queries such as `&`
- [ ] 3.4 Implement lexical ranking with title and frequency boosts
- [ ] 3.5 Generate result snippets from the first matching context

## 4. Backend API

- [ ] 4.1 Implement `GET /v1` to serve the search page
- [ ] 4.2 Implement `POST /v1/documents` for document ingestion
- [ ] 4.3 Implement `GET /v1/search?q=...` for keyword search
- [ ] 4.4 Add request validation and error handling

## 5. Frontend Search Page

- [ ] 5.1 Build the search input and results layout
- [ ] 5.2 Connect the page to the backend search API
- [ ] 5.3 Render loading, empty, and error states
- [ ] 5.4 Render result title, snippet, and score

## 6. Verification

- [ ] 6.1 Add tests for HTML extraction and tokenization
- [ ] 6.2 Add integration tests for `OOM`, `故障`, `replication`, `CDN`, and `&`
- [x] 6.3 Manually verify the frontend search flow

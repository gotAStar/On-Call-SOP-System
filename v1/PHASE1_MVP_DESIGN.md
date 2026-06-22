# Phase 1 MVP Design Doc

## 1. Goal

Build a minimal keyword search engine for the On-Call SOP corpus under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.

The phase-1 product must provide:
- A backend HTTP API.
- A frontend search page.
- A search implementation that indexes the visible HTML content of the SOP files.

The implementation code for this phase should live under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v1`.

The goal is not to build semantic search, agent workflows, or a production-grade distributed search system. Phase 1 should be simple, correct, and easy to extend into phases 2 and 3.

## 2. Scope

### In scope
- Load all HTML files from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
- Accept document uploads through `POST /v1/documents`.
- Support keyword search through `GET /v1/search?q=...`.
- Serve a basic search UI at `GET /v1`.
- Return ranked matches with title, snippet, and score.
- Handle visible text search in Chinese and English.
- Support exact literal search for symbols such as `&`.
- Ignore script content when indexing.

### Out of scope
- Semantic search.
- Embeddings or vector databases.
- User accounts, auth, or permissions.
- Database persistence.
- Background jobs or incremental sync.
- Fuzzy matching, stemming, synonyms, or ML ranking.
- Phase 3 agent features.

## 3. Product Requirements

### Functional requirements
1. Index SOP HTML documents from the provided data directory.
2. Search documents by keyword.
3. Rank results by relevance.
4. Return a short snippet showing the matched context.
5. Show a frontend page where users can type queries and view results.

### Validation cases from the README
- `OOM` should match `sop-001`.
- `故障` should match multiple SOPs.
- `replication` should return no result because it appears only in script tags.
- `CDN` should match `sop-003` and `sop-010`.
- `&` should match documents containing the literal character after HTML decoding.

## 4. Recommended Tech Shape

The implementation can use any stack, but the cleanest MVP shape is:

- Frontend: static single-page UI or server-rendered minimal page.
- Backend: one HTTP service.
- Search index: in-memory inverted index.
- Data source: HTML files in `Development/data/`.

This keeps the system fast to build and easy to reason about.

## 5. MVP Architecture Overview

The phase-1 MVP should be organized around four core parts:

- Backend: exposes HTTP APIs and owns indexing/search orchestration.
- Frontend: provides the search page and renders results.
- Data layer: stores the HTML corpus and the derived searchable document state.
- Keyword search logic: extracts text, tokenizes content, builds the inverted index, and ranks results.

```mermaid
flowchart TB
  U[User] --> B[Browser]
  B --> FE["Frontend /v1"]
  FE --> API["Backend API"]
  API --> KS["Keyword search logic"]
  KS --> DL["Data layer: Development/data/*.html + derived index"]
```

## 6. Backend

### Responsibilities
- Serve the search page at `GET /v1`.
- Expose the document ingestion API at `POST /v1/documents`.
- Expose the search API at `GET /v1/search?q=...`.
- Load the initial corpus on startup.
- Coordinate indexing and querying.

### API surface
- `POST /v1/documents`
  - Accepts `{ "id": "...", "html": "<html>...</html>" }`.
  - Parses the HTML.
  - Extracts searchable text.
  - Updates the search index.
- `GET /v1/search?q=...`
  - Executes keyword search.
  - Returns ranked results.
- `GET /v1`
  - Serves the search page.

### Backend design notes
- Keep the service stateless except for the in-memory index.
- Use a single search service instance for phase 1.
- Keep route handlers thin; move parsing and ranking into reusable service functions.

## 7. Frontend

### Responsibilities
- Provide a single search input.
- Call the backend search API.
- Render ranked results.
- Display loading, empty, and error states.

### Minimal UI
- Search bar.
- Result count.
- Results list.
- Title, snippet, and score per result.

### Frontend behavior
- Submit on Enter.
- Optionally sync the query to the URL.
- Re-render results without a full page reload.

The frontend should stay lightweight. It only needs to call the backend API and render results.

## 8. Data Layer

The data layer has two parts:

- Source corpus: the provided HTML files under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
- Derived search state: the parsed text and inverted index built from those files.

### Data responsibilities
- Read the corpus files at startup.
- Store document metadata in memory after parsing.
- Keep the inverted index in memory.
- Replace a document's derived search state when `POST /v1/documents` re-ingests the same id.

### Data model
```ts
type Document = {
  id: string;
  title: string;
  html: string;
  plainText: string;
  tokens: string[];
};
```

```ts
type SearchResult = {
  id: string;
  title: string;
  snippet: string;
  score: number;
};
```

```ts
type InvertedIndex = Map<string, Map<string, number>>;
```

Meaning:
- Key: token.
- Value: map of `docId -> token frequency`.

The index can be kept entirely in memory for phase 1.

## 9. Keyword Search Logic

This is the core of phase 1.

### 9.1 Indexing pipeline
1. Read every HTML file from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
2. Parse each file with an HTML parser.
3. Strip out `<script>`, and preferably `<style>` and `<noscript>`.
4. Decode HTML entities.
5. Extract title from `<title>`, fallback to the first `<h1>`.
6. Extract all visible text from the body.
7. Normalize and tokenize the text.
8. Add tokens to the inverted index.

### 9.2 Runtime upload
1. Receive a new HTML document through `POST /v1/documents`.
2. Repeat the same parse/extract/tokenize pipeline.
3. Insert or replace the document in the index.

### 9.3 Text normalization
- Decode HTML entities.
- Convert ASCII letters to lowercase.
- Preserve Chinese characters.
- Preserve punctuation only when needed for exact literal search.
- Collapse repeated whitespace.

### 9.4 Tokenization
The tokenizer should support mixed-language content:
- English words split on whitespace and punctuation.
- Chinese text should be tokenized into useful search units.
- Simple implementation options:
  - Use a Chinese segmentation library.
  - Or use a deterministic fallback such as bigram tokenization.

### 9.5 Query processing
1. Read `q`.
2. Trim the input.
3. Normalize the query using the same rules as the index.
4. Tokenize the query.
5. Look up candidate documents from the inverted index.
6. Score candidates.
7. Generate snippets.
8. Return top results.

### 9.6 Special-case literal search
Some queries are symbols or punctuation only, such as `&`.
For these queries:
- Search the normalized plain text directly.
- Do not rely only on word tokenization.

This ensures the README validation case for `q=&` works.

### 9.7 Ranking strategy
Phase 1 should use a simple lexical ranking model.

#### Scoring signals
- Token frequency in document body.
- Exact title match boost.
- Query term coverage.
- Shorter snippet proximity boost, if easy to implement.

#### Suggested score formula
```text
score = body_match_score + title_boost + coverage_boost
```

This does not need to be mathematically perfect. It only needs to produce intuitive keyword relevance.

### 9.8 Snippet generation
Snippet should:
- Show a short window around the first match.
- Prefer visible text, not HTML.
- Highlight matched keywords in the frontend if practical.
- Truncate to a reasonable length.

Suggested behavior:
- Find the first matched token position.
- Take about 30 to 80 characters around that position.
- Add ellipses if text is truncated.

## 10. API Contract

### Why this matters
The README explicitly expects `replication` not to match because it only appears in script tags. That means the parser must index visible text only, not raw HTML source.

### Empty query behavior
- Return no results.
- The UI should show an empty prompt rather than an error.

### `POST /v1/documents`

Request:
```json
{
  "id": "sop-001",
  "html": "<html>...</html>"
}
```

Response:
```json
{
  "id": "sop-001",
  "title": "后端服务 On-Call SOP"
}
```

### `GET /v1/search?q=OOM`

Response:
```json
{
  "query": "OOM",
  "results": [
    {
      "id": "sop-001",
      "title": "后端服务 On-Call SOP",
      "snippet": "...",
      "score": 1.0
    }
  ]
}
```

### Error handling
- Invalid body: `400`.
- Missing `q`: `400`.
- Internal failure: `500`.

### Ranking expectations
- Documents with query terms in title should rank higher.
- Documents with more occurrences should rank higher.
- Documents with only incidental matches should rank lower.

## 11. Implementation Layout

A simple repo layout could look like:

```text
Development/
  data/
    sop-001.html
    ...
  v1/
    backend/
      src/
        server.*
        routes/
        services/
        search/
    frontend/
      src/
        app.*
        components/
        api/
    shared/
```

If the project is kept even smaller, frontend and backend can live in one server with a small static asset bundle inside `Development/v1`.

## 12. Testing Strategy

### Unit tests
- HTML extraction.
- Tokenization.
- Query normalization.
- Search ranking.
- Snippet generation.

### Integration tests
- `GET /v1/search?q=OOM`.
- `GET /v1/search?q=故障`.
- `GET /v1/search?q=replication`.
- `GET /v1/search?q=CDN`.
- `GET /v1/search?q=&`.

### Manual checks
- Search page loads.
- Search results render correctly.
- Uploaded documents become searchable.

## 13. Risks and Mitigations

### Risk: Chinese tokenization quality
Mitigation:
- Use a proven segmentation library if available.
- Otherwise use a deterministic fallback and accept limited recall in phase 1.

### Risk: Symbol queries fail
Mitigation:
- Add literal substring matching for punctuation-only queries.

### Risk: Script content leaks into search
Mitigation:
- Parse HTML DOM and exclude script/style content explicitly.

### Risk: Snippet quality is weak
Mitigation:
- Keep snippets simple and deterministic for phase 1.

## 14. Phase Boundaries

### Phase 1 delivers
- Keyword search over visible SOP content.
- Search UI.
- HTTP API.

### Phase 2 will add
- Semantic search.
- Better ranking beyond keywords.

### Phase 3 will add
- Conversational agent behavior.
- File-reading tool use.

## 15. MVP Acceptance Criteria

Phase 1 is done when:
- All provided HTML docs can be indexed.
- Search returns correct keyword matches for the README validation cases.
- The frontend can query the API and render results.
- Script-only text does not appear in search results.
- Literal punctuation queries such as `&` work.

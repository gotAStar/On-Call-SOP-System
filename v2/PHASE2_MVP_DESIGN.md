# Phase 2 MVP Design Doc

## 1. Goal

Build a minimal semantic search engine for the On-Call SOP corpus under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.

The phase-2 product must provide:
- A backend HTTP API for semantic search.
- A frontend search page for phase 2.
- A hybrid retrieval pipeline that combines lexical search and embedding retrieval.
- A reranking stage that returns results ordered by relevance.

The implementation code for this phase should live under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v2`.

The goal is to move beyond exact keyword matching from phase 1 and support semantically related queries such as:
- `服务器挂了`
- `黑客攻击`
- `机器学习模型出问题`

Phase 2 should remain simple enough to run locally, while being structured so phase 3 can reuse retrieval and ranking components.

## 2. Scope

### In scope
- Load all HTML files from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
- Support semantic search through `GET /v2/search?q=...`.
- Serve a basic search UI at `GET /v2`.
- Reuse visible-text extraction from the SOP HTML corpus.
- Load and use metadata from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json`.
- Build a hybrid search pipeline with:
  - BM25 retrieval.
  - Embedding retrieval.
  - Reciprocal Rank Fusion (RRF).
  - Cross-encoder reranking.
- Return ranked matches with title, snippet, and score.
- Support Chinese semantic matching and mixed Chinese-English technical terminology.

### Out of scope
- Agent workflows or conversational orchestration.
- Multi-turn reasoning.
- User accounts, auth, or permissions.
- Production vector database infrastructure.
- Distributed indexing.
- Online learning or feedback loops.
- Query rewriting with external LLM calls unless explicitly added later.

## 3. Product Requirements

### Functional requirements
1. Search the SOP corpus semantically, even when the query text does not appear exactly in the document.
2. Rank results by relevance.
3. Return a short snippet showing useful evidence from the matched document.
4. Show a frontend page where users can type queries and view results.
5. Keep the implementation local and practical for the demo corpus.
6. Use both document content and structured metadata to improve semantic retrieval and ranking quality.

### Validation cases from the README
- `服务器挂了` should rank `sop-001` and `sop-004` near the top.
- `黑客攻击` should rank `sop-005` near the top.
- `机器学习模型出问题` should rank `sop-008` near the top.

## 4. Recommended Tech Shape

The cleanest MVP shape is:

- Frontend: static single-page UI or server-rendered minimal page.
- Backend: one HTTP service.
- Lexical retrieval: in-memory BM25 index.
- Semantic retrieval: local embedding model with in-memory vector index.
- Fusion: RRF over the two retrieval result lists.
- Reranking: local cross-encoder over merged candidates.
- Data source: HTML files in `Development/data/`.

This keeps the system small, testable, and easy to extend.

## 5. MVP Architecture Overview

The phase-2 MVP should be organized around five core parts:

- Backend: exposes HTTP APIs and orchestrates the retrieval pipeline.
- Frontend: provides the search page and renders results.
- Data layer: stores the HTML corpus, metadata, and derived retrieval state.
- Hybrid retrieval logic: runs BM25 and embedding search in parallel.
- Reranking logic: scores fused candidates with a cross-encoder and returns the final ranking.

```mermaid
flowchart TB
  U[User] --> B[Browser]
  B --> FE["Frontend /v2"]
  FE --> API["Backend API"]
  API --> ORCH["Search orchestrator"]
  ORCH --> BM25["BM25 retrieval top-5"]
  ORCH --> EMB["Embedding retrieval top-5"]
  BM25 --> RRF["RRF fusion"]
  EMB --> RRF
  RRF --> CE["Cross-encoder rerank merged candidates"]
  CE --> RES["Final top-3 results"]
  ORCH --> DL["Data layer: documents, metadata, lexical index, embeddings"]
```

## 6. Backend

### Responsibilities
- Serve the semantic search page at `GET /v2`.
- Expose the search API at `GET /v2/search?q=...`.
- Load the initial corpus on startup.
- Build and hold the lexical and semantic retrieval state.
- Orchestrate hybrid retrieval, fusion, reranking, and response formatting.

### API surface
- `GET /v2/search?q=...`
  - Normalizes the query.
  - Runs BM25 and embedding retrieval.
  - Fuses candidates with RRF.
  - Reranks candidates with a cross-encoder.
  - Returns final top-3 results.
- `GET /v2`
  - Serves the search page.

### Backend design notes
- Keep route handlers thin.
- Put retrieval, fusion, and reranking in reusable service modules.
- Make model loading explicit during startup so query-time latency is stable.
- Reuse phase-1 parsing and snippet generation where possible.

## 7. Frontend

### Responsibilities
- Provide a single search input.
- Call the backend semantic search API.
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

The frontend does not need to expose internal retrieval details for the MVP.

## 8. Data Layer

The data layer has four parts:

- Source corpus: the provided HTML files under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
- Optional metadata: structured metadata such as departments and key topics from `document_metadata.json`.
- Structured metadata: departments and key topics from `document_metadata.json`, treated as part of the searchable semantic representation.
- Derived lexical state: parsed text and BM25 index.
- Derived semantic state: document embeddings and vector lookup structures.

### Data responsibilities
- Read the corpus files at startup.
- Read `document_metadata.json` at startup.
- Parse visible text from the HTML files.
- Join each HTML document with its metadata by `document_id`.
- Store document metadata in memory after parsing.
- Build and keep the BM25 retrieval state in memory.
- Build and keep the document embedding state in memory.
- Provide stable document identifiers across all retrieval stages.

### Data model
```ts
type Document = {
  id: string;
  title: string;
  html: string;
  plainText: string;
  snippetSource: string;
  department: string;
  keyTopics: string[];
  semanticText: string;
};
```

```ts
type RetrievalCandidate = {
  id: string;
  title: string;
  snippet: string;
  department?: string;
  keyTopics?: string[];
  bm25Rank?: number;
  embeddingRank?: number;
  rrfScore?: number;
  rerankScore?: number;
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

### Stored retrieval state
- `documentsById`
- `bm25Index`
- `documentEmbeddings`
- `metadataById`

### Metadata usage
The metadata file `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` should be treated as a first-class input in phase 2 rather than a passive attachment.

It contributes:
- `department`
- `key_topics`

These fields should be used to:
- enrich each document's semantic representation,
- improve embedding retrieval recall for paraphrased operational queries,
- provide additional features to the reranking stage,
- and support clearer snippets or labels in later iterations.

For phase 2, all of this can remain in memory.

## 9. Semantic Search Logic

This is the core of phase 2.

## 9.1 Indexing pipeline
1. Read every HTML file from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\`.
2. Parse each file with an HTML parser.
3. Strip out `<script>`, and preferably `<style>` and `<noscript>`.
4. Decode HTML entities.
5. Extract title from `<title>`, fallback to the first `<h1>`.
6. Extract all visible text from the body.
7. Normalize text for lexical retrieval.
8. Load the matching metadata record from `document_metadata.json`.
9. Build the BM25 document representation from visible text, and optionally include metadata fields if they help lexical recall.
10. Build a semantic document text by combining:
   - title,
   - visible text,
   - department,
   - key topics.
11. Build document embeddings from this semantic document text.
12. Store the derived retrieval state in memory.

## 9.2 Query processing
1. Read `q`.
2. Trim and validate the input.
3. Build the lexical query representation for BM25.
4. Build the embedding query representation for semantic retrieval.
5. Run BM25 retrieval and embedding retrieval in parallel.
6. Merge and deduplicate the candidates.
7. Compute fused scores with RRF.
8. Select the merged candidate set for reranking.
9. Run cross-encoder reranking over the merged candidates using both document content and metadata context.
10. Return the final top-3 results.

## 9.3 Retrieval pipeline

### Stage 1: BM25 retrieval
- Purpose: capture exact terms and domain terminology.
- Examples:
  - `OOM`
  - `CDN`
  - `GPU`
  - `DNS`
  - `DDoS`
- Metadata can also help lexical matching when department names or key topics align directly with the query.
- Output: top-5 candidates.

### Stage 2: Embedding retrieval
- Purpose: capture semantic similarity and paraphrase matching.
- Examples:
  - `服务器挂了` -> backend or SRE incident handling docs.
  - `黑客攻击` -> security-related incident docs.
  - `机器学习模型出问题` -> AI model service docs.
- The embedding input should include both visible document content and metadata fields so queries can match concepts reflected more clearly in metadata than in body text.
- Output: top-5 candidates.

### Stage 3: Merge and deduplicate
- Merge the BM25 and embedding candidate lists by `document id`.
- Keep rank positions from both retrieval sources for fusion.
- Preserve all merged unique candidates, up to the full 10-document demo corpus.

### Stage 4: RRF fusion
- Use Reciprocal Rank Fusion to combine BM25 and embedding rankings.
- Rank the full merged candidate set.
- Keep all merged candidates for the next stage, up to 10 documents.

Suggested RRF formula:
```text
RRF(d) = Σ 1 / (k + rank_i(d))
```

Where:
- `rank_i(d)` is the rank of document `d` in retrieval list `i`.
- `k` is the smoothing constant, commonly `60`.

Why RRF is recommended:
- It avoids score normalization issues between BM25 and embedding similarity.
- It is robust for small corpora.
- It works well when the two retrievers have different scoring scales.

### Stage 5: Cross-encoder reranking
- Input: all merged RRF-ranked candidates, up to 10.
- Score each query-document pair directly.
- Use a rerank text that includes:
  - title,
  - selected visible content,
  - department,
  - key topics.
- Produce the final relevance order.
- This stage is responsible for the final ranking quality.

### Stage 6: Final result output
- Return the final top-3 documents.
- Include:
  - `id`
  - `title`
  - `snippet`
  - `score`

## 9.4 Top-k configuration

The recommended top-k values for this MVP are:

| Stage | Top-k |
| --- | ---: |
| BM25 retrieval | 5 |
| Embedding retrieval | 5 |
| RRF fused candidates | all merged docs, up to 10 |
| Cross-encoder rerank | all merged docs, up to 10 |
| Final returned results | 3 |

### Why this configuration is recommended
- The demo corpus has only 10 documents.
- Top-5 from each retriever is enough to give both lexical and semantic coverage.
- Reranking all merged candidates is cheap at this corpus size.
- Returning top-3 keeps the API and UI focused while preserving strong internal recall.

## 9.5 Text normalization

For BM25:
- Decode HTML entities.
- Convert ASCII letters to lowercase.
- Preserve Chinese characters.
- Collapse repeated whitespace.

For embeddings:
- Preserve the visible semantic content of the document.
- Concatenate title, body text, department, and key topics into one semantic text field.

For metadata:
- Normalize `department` and `key_topics` using the same Unicode-safe text normalization rules.
- Preserve the original metadata values for display and downstream features.

The two retrieval views should share the same source text but can use different query/document preprocessing rules.

## 9.6 Snippet generation

Snippet should:
- Show a short window from visible text.
- Prefer the most relevant matched area when possible.
- Avoid showing raw HTML.
- Stay deterministic and concise.

Suggested fallback strategy:
1. Prefer snippet positions based on BM25 token hits if available.
2. Otherwise use the opening relevant paragraph or first informative section.
3. Truncate to a reasonable length.

## 10. API Contract

### Empty query behavior
- Return no results.
- The UI should show an empty prompt rather than an error.

### `GET /v2/search?q=服务器挂了`

Response:
```json
{
  "query": "服务器挂了",
  "results": [
    {
      "id": "sop-001",
      "title": "后端服务 On-Call SOP",
      "snippet": "...",
      "score": 0.92
    },
    {
      "id": "sop-004",
      "title": "SRE On-Call SOP",
      "snippet": "...",
      "score": 0.89
    }
  ]
}
```

### Error handling
- Missing `q`: `400`.
- Internal retrieval or model failure: `500`.

### Ranking expectations
- Semantically relevant results should rank above exact but weak lexical matches.
- Exact technical matches should still be preserved when strongly relevant.
- The final ordering should come from the cross-encoder reranking stage.

## 11. Implementation Layout

A simple repo layout could look like:

```text
Development/
  data/
    sop-001.html
    ...
    document_metadata.json
  v2/
    backend/
      src/
        server.*
        routes/
        services/
        retrieval/
        ranking/
    frontend/
      src/
        app.*
        components/
        api/
    shared/
```

If the project is kept smaller, frontend and backend can live in one server inside `Development/v2`.

## 12. Testing Strategy

### Unit tests
- HTML extraction.
- BM25 indexing and retrieval.
- Embedding generation pipeline.
- RRF fusion logic.
- Cross-encoder rerank orchestration.
- Snippet generation.

### Integration tests
- `GET /v2/search?q=服务器挂了`.
- `GET /v2/search?q=黑客攻击`.
- `GET /v2/search?q=机器学习模型出问题`.
- Empty query behavior.

### Manual checks
- Search page loads.
- Search results render correctly.
- Semantically related results rank above weak lexical matches.

## 13. Risks and Mitigations

### Risk: embedding model quality is weak for mixed Chinese-English SOP content
Mitigation:
- Choose a multilingual embedding model that handles Chinese well.
- Validate against the README example queries.

### Risk: BM25 dominates too much and reduces semantic recall
Mitigation:
- Use BM25 only as one retrieval source.
- Let fusion and reranking determine final ranking.

### Risk: candidate pool is too small before reranking
Mitigation:
- Keep all merged unique candidates, up to the full 10-document demo set.

### Risk: cross-encoder is too heavy for local execution
Mitigation:
- Use a smaller multilingual reranker model if needed.
- Load the model once at startup.

### Risk: snippet quality does not reflect semantic relevance well
Mitigation:
- Keep snippet generation deterministic for the MVP.
- Improve snippet selection later if needed.

## 14. Phase Boundaries

### Phase 2 delivers
- Semantic search over visible SOP content.
- Hybrid retrieval using BM25 and embeddings.
- RRF fusion.
- Cross-encoder reranking.
- Search UI.
- HTTP API.

### Phase 3 will add
- Conversational agent behavior.
- Tool-driven document reading.
- Multi-document answer synthesis.

## 15. MVP Acceptance Criteria

Phase 2 is done when:
- All provided HTML docs can be indexed for both lexical and semantic retrieval.
- `服务器挂了` ranks `sop-001` and `sop-004` near the top.
- `黑客攻击` ranks `sop-005` near the top.
- `机器学习模型出问题` ranks `sop-008` near the top.
- The frontend can query the API and render results.
- The final result ordering is produced by the reranking stage.

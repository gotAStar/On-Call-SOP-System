## 1. Project Setup

- [x] 1.1 Create the phase-2 application structure under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v2`
- [x] 1.2 Add backend, frontend, and shared module folders for the semantic-search pipeline
- [x] 1.3 Configure the project to read the SOP corpus and `document_metadata.json` from `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`
- [x] 1.4 Select and wire local model/runtime dependencies for embeddings and cross-encoder reranking

## 2. Data Preparation and Indexing

- [x] 2.1 Reuse or port visible-text HTML extraction for phase 2
- [x] 2.2 Exclude script, style, and noscript content from the searchable body text
- [x] 2.3 Load and validate `document_metadata.json` records by `document_id`
- [x] 2.4 Join each SOP document with its `department` and `key_topics` metadata
- [x] 2.5 Build the lexical document representation for BM25
- [x] 2.6 Build the semantic document text from title, visible text, department, and key topics
- [x] 2.7 Generate and store document embeddings for the phase-2 corpus at startup

## 3. Hybrid Retrieval and Ranking

- [x] 3.1 Implement BM25 retrieval with top-5 candidate output
- [x] 3.2 Implement embedding retrieval with top-5 candidate output
- [x] 3.3 Run BM25 and embedding retrieval in parallel for each query
- [x] 3.4 Merge and deduplicate candidates by document id
- [x] 3.5 Implement Reciprocal Rank Fusion over the merged candidate set
- [x] 3.6 Pass all merged candidates up to 10 into the reranking stage
- [x] 3.7 Implement cross-encoder reranking using document content plus metadata context
- [x] 3.8 Return final top-3 semantic-search results with stable scores
- [x] 3.9 Generate visible-text snippets for final results

## 4. Backend API

- [x] 4.1 Implement `GET /v2` to serve the semantic search page
- [x] 4.2 Implement `GET /v2/search?q=...` for the semantic-search pipeline
- [x] 4.3 Add query validation, empty-query handling, and error responses
- [x] 4.4 Ensure model loading and index initialization happen during startup

## 5. Frontend Search Page

- [x] 5.1 Build the phase-2 search input and results layout
- [x] 5.2 Connect the frontend to `GET /v2/search`
- [x] 5.3 Render loading, empty, and error states
- [x] 5.4 Render result title, snippet, and score for the top-3 ranked results

## 6. Verification

- [x] 6.1 Add unit tests for metadata loading and document joining
- [x] 6.2 Add unit tests for BM25 retrieval, embedding retrieval, and RRF fusion
- [x] 6.3 Add unit tests for cross-encoder rerank orchestration and final top-3 selection
- [x] 6.4 Add integration tests for `服务器挂了`, `黑客攻击`, and `机器学习模型出问题`
- [x] 6.5 Manually verify the local `/v2` search flow and semantic ranking behavior

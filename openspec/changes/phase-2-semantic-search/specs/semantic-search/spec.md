## ADDED Requirements

### Requirement: Search SOPs semantically
The system MUST support semantic search over the phase-2 SOP corpus so that relevant documents can be returned even when the query text does not appear exactly in the document body.

#### Scenario: Match a backend outage paraphrase
- **WHEN** a user searches for `服务器挂了`
- **THEN** the system MUST return semantically relevant documents including `sop-001` and `sop-004`

#### Scenario: Match a security incident paraphrase
- **WHEN** a user searches for `黑客攻击`
- **THEN** the system MUST rank `sop-005` near the top of the results

#### Scenario: Match an AI model issue paraphrase
- **WHEN** a user searches for `机器学习模型出问题`
- **THEN** the system MUST rank `sop-008` near the top of the results

### Requirement: Use hybrid retrieval for candidate generation
The system MUST generate semantic-search candidates by running BM25 retrieval and embedding retrieval in parallel over the same document set.

#### Scenario: Retrieve lexical and semantic candidates together
- **WHEN** a semantic search query is executed
- **THEN** the system MUST run BM25 retrieval for the top 5 candidates and embedding retrieval for the top 5 candidates before fusion

### Requirement: Use metadata as a retrieval and ranking signal
The system MUST use `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` as a first-class input for semantic retrieval and ranking.

#### Scenario: Enrich document representation with metadata
- **WHEN** the phase-2 corpus is indexed
- **THEN** the system MUST join each document with its `department` and `key_topics` metadata and include that information in the semantic document representation

#### Scenario: Use metadata during reranking
- **WHEN** a document is scored in the reranking stage
- **THEN** the system MUST score the query against document content plus the joined metadata context

### Requirement: Fuse retrieval results with Reciprocal Rank Fusion
The system MUST merge the BM25 and embedding candidate lists using Reciprocal Rank Fusion before reranking.

#### Scenario: Fuse merged candidates
- **WHEN** BM25 and embedding retrieval both return candidate lists
- **THEN** the system MUST merge unique candidates, compute an RRF score for each candidate, and keep all merged candidates up to 10 for reranking

### Requirement: Rerank fused candidates before returning results
The system MUST rerank merged semantic-search candidates with a cross-encoder and use the reranked order as the final result order.

#### Scenario: Return reranked final results
- **WHEN** fused candidates are available
- **THEN** the system MUST rerank all merged candidates up to 10 and return the final top 3 results in reranked order

### Requirement: Return snippets for semantic search results
The system MUST return a short snippet derived from visible document text for each semantic-search result.

#### Scenario: Provide visible-text evidence
- **WHEN** a semantic-search result is returned
- **THEN** the system MUST include a snippet from visible document text rather than raw HTML or metadata-only text

### Requirement: Serve a phase-2 semantic search interface
The system MUST expose a phase-2 search page and search API under the `/v2` route prefix.

#### Scenario: Render the semantic search page
- **WHEN** a user opens `GET /v2`
- **THEN** the system MUST return a search page that can submit semantic queries and display ranked results

#### Scenario: Return structured semantic search results
- **WHEN** a client requests `GET /v2/search?q=<query>`
- **THEN** the system MUST return a JSON response containing the original query and the ranked result list

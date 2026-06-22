## Context

Phase 2 introduces semantic search for the On-Call SOP corpus. The corpus lives in `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`, the phase-2 implementation must live under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v2`, and the retrieval layer should remain local and lightweight for the demo corpus.

Phase 1 already established document parsing, visible-text extraction, snippet generation, and a lightweight HTTP/UI shape. Phase 2 extends that foundation by adding a hybrid retrieval pipeline that combines lexical retrieval, semantic retrieval, fusion, metadata-aware ranking, and final reranking.

The corpus is small, mixed-language, and domain-specific. It contains Chinese operational language, English acronyms such as `OOM`, `CDN`, `GPU`, `DNS`, and `DDoS`, and structured metadata in `document_metadata.json`. That mix makes pure lexical search too weak for paraphrases and pure embedding search too risky for exact operational terms, so the design needs both.

## Goals / Non-Goals

**Goals:**
- Implement phase-2 semantic search over the SOP corpus through `GET /v2/search?q=...`.
- Serve a phase-2 search page at `GET /v2`.
- Use hybrid retrieval with BM25 top-5 and embedding top-5 in parallel.
- Fuse merged candidates with RRF and rerank all merged candidates up to 10 with a cross-encoder.
- Use both visible document content and `document_metadata.json` as retrieval and ranking inputs.
- Return final top-3 ranked results with snippets.
- Keep the implementation local, deterministic, and scoped to `Development/v2`.

**Non-Goals:**
- Agent reasoning or conversational orchestration.
- External vector databases or distributed infrastructure.
- Fine-tuning custom embedding or reranking models.
- Online feedback loops, learning-to-rank, or query rewriting.
- Cross-phase refactors outside what phase 2 needs to operate.

## Decisions

- Use a single phase-2 service inside `Development/v2`.
  - Rationale: the corpus and runtime are small, and the user wants a locally runnable result that is easy to inspect.
  - Alternative considered: separate retrieval services or a shared multi-phase runtime. Rejected because it adds coordination complexity without MVP benefit.

- Reuse visible-text extraction from phase 1 and keep HTML parsing strict.
  - Rationale: phase 1 already established the requirement to search only visible content and exclude script content.
  - Alternative considered: re-embedding raw HTML or indexing all HTML source. Rejected because it would pollute retrieval with non-user-visible text.

- Run BM25 and embedding retrieval in parallel.
  - Rationale: BM25 is strong for exact technical tokens and metadata-aligned keywords, while embeddings are strong for paraphrase and semantic recall. Parallel retrieval maximizes recall before fusion.
  - Alternative considered: sequential filtering, such as BM25 first and semantic retrieval second. Rejected because relevant semantically matched documents could be lost before the semantic stage sees them.

- Use BM25 top-5 and embedding top-5 as the first-stage candidate sources.
  - Rationale: with only 10 demo documents, top-5 from each retriever gives enough coverage while keeping the pipeline simple and predictable.
  - Alternative considered: top-3 or top-10 for first-stage retrieval. Rejected because top-3 is too tight for recall and top-10 is unnecessary at the first stage for this corpus size.

- Use Reciprocal Rank Fusion instead of weighted score fusion.
  - Rationale: BM25 scores and embedding similarity scores are on different scales, and RRF avoids brittle normalization logic while remaining robust on small corpora.
  - Alternative considered: weighted score fusion. Rejected for the MVP because it requires more tuning and is easier to miscalibrate.

- Rerank all merged unique candidates up to 10 with a cross-encoder.
  - Rationale: the corpus is small enough that reranking the full merged candidate set is cheap, and this avoids cutting off potentially relevant documents before the best ranking stage.
  - Alternative considered: reranking only the RRF top-5. Rejected because it reduces recall with little or no practical latency benefit at this size.

- Treat `document_metadata.json` as a first-class semantic input.
  - Rationale: `department` and `key_topics` often express the incident intent more directly than the long SOP body text. This helps both semantic recall and final ranking.
  - Alternative considered: metadata for display only. Rejected because it misses a high-signal input already available in the project.

- Build one semantic document text per document from title, visible body text, department, and key topics.
  - Rationale: this gives the embedding retriever and reranker a consistent document view that includes both unstructured and structured signals.
  - Alternative considered: separate embeddings for body and metadata. Rejected for MVP simplicity.

- Keep snippets deterministic and body-text based.
  - Rationale: snippets are for user evidence and should come from visible document content, even when metadata helps retrieval.
  - Alternative considered: metadata-only snippets or generative summaries. Rejected because they reduce traceability to the source SOP text.

## Risks / Trade-offs

- [Embedding model quality on mixed Chinese-English SOP content] -> Choose a multilingual model, validate against the README queries, and keep BM25 plus metadata as complementary recall paths.
- [Cross-encoder latency or memory cost] -> Load the model once at startup, prefer a smaller multilingual reranker if needed, and keep rerank candidate count capped at 10.
- [Metadata can overpower body content if weighted too strongly] -> Use metadata as an enrichment signal rather than the only signal, and preserve reranking over the combined document view.
- [Parallel retrieval adds more moving parts than phase 1] -> Keep the orchestration module explicit and test each stage independently: BM25, embeddings, RRF, rerank.
- [Snippet selection may not perfectly reflect semantic matches] -> Reuse deterministic snippet extraction from visible body text and treat snippet improvement as a later enhancement.

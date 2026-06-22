## Context

Phase 1 introduces keyword search for the On-Call SOP corpus. The corpus lives in `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`, and the implementation code should live under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v1`.

The phase-1 system must expose a backend API, a lightweight frontend search page, and an in-memory search index over the HTML corpus. The search logic must index visible text only and ignore script content.

## Goals / Non-Goals

**Goals:**
- Implement a keyword-only search experience for SOP HTML documents.
- Support document ingestion and search through `/v1` APIs.
- Provide a minimal frontend page for query input and result rendering.
- Keep the implementation small, deterministic, and easy to extend.

**Non-Goals:**
- Semantic search or embeddings.
- Persistence beyond process memory.
- Agent behavior or conversational interactions.
- Multi-tenant access control or authentication.

## Decisions

- Use a single backend service with an in-memory inverted index.
  - Rationale: phase 1 has a small corpus and no persistence requirement, so a simple in-memory design minimizes complexity.
  - Alternative considered: external search engine or database-backed indexing. Rejected because it adds unnecessary operational overhead for the MVP.

- Parse HTML into visible text before indexing.
  - Rationale: the README requires `replication` to return no results when it appears only inside script tags.
  - Alternative considered: raw HTML substring search. Rejected because it would incorrectly index non-visible content.

- Support a literal-search fallback for punctuation-only queries.
  - Rationale: the README includes `q=&`, which must match documents containing the literal character after HTML decoding.
  - Alternative considered: token-only search. Rejected because symbol queries would fail.

- Keep frontend and backend inside `Development/v1`.
  - Rationale: the implementation root is explicitly scoped to that folder and the phase should remain self-contained.
  - Alternative considered: separate repo packages or service directories outside `v1`. Rejected because it complicates setup for a small MVP.

- Use lexical ranking with simple boosts for title and term frequency.
  - Rationale: phase 1 only needs keyword relevance, not semantic ranking.
  - Alternative considered: fuzzy or semantic scoring. Rejected until phase 2.

## Risks / Trade-offs

- [Chinese tokenization quality] → Use a proven tokenizer if available, otherwise use a deterministic fallback and accept lower recall.
- [Literal symbol queries are special cases] → Keep a direct substring fallback for non-token queries and normalize both corpus text and query consistently.
- [In-memory index resets on restart] → Rebuild the index from `Development/data` at startup and treat the corpus as the source of truth.
- [Snippet quality may be basic] → Generate snippets from the first match window and keep the behavior deterministic.

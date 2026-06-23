## Context

The current Phase 3 agent already follows a metadata-first question-answering flow in several places, but its implementation still embeds corpus-specific assumptions through hard-coded SOP ids, routing hints, and document-specific boosts. That makes the system fragile when the data directory changes, because newly added SOP files may exist on disk without becoming routable unless code or metadata is updated manually.

This change aims to make Phase 3 future-proof for reviewer-added SOP files under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`. The system should be able to:
- discover new SOP HTML files during startup synchronization,
- generate or refresh metadata automatically,
- persist the metadata index,
- and then use only the synchronized metadata as routing context at question time.

The main constraint is important:
- during question answering, SOP body content must not be accessed until an explicit `readFile(filename)` call occurs.

That means startup synchronization may inspect the data directory and parse files to prepare metadata, but the runtime answer loop must remain metadata-first and explicit-file-read-only.

## Goals / Non-Goals

**Goals:**
- Remove hard-coded routing logic tied to the current SOP set.
- Make `document_metadata.json` the single routing source of truth.
- Add startup synchronization between the metadata file and the SOP directory.
- Automatically generate metadata for newly detected SOP files by parsing HTML and inferring document properties from content.
- Route questions by passing synchronized metadata plus the user question to the LLM router.
- Preserve the rule that SOP content is not used during answering before explicit `readFile(filename)` calls.

**Non-Goals:**
- Change the tool contract away from `readFile(fname)`.
- Allow directory listing or wildcard access in the agent tool.
- Introduce new external storage or search systems.
- Require manual metadata maintenance for new files.
- Change the answer synthesis architecture beyond what is needed to consume synchronized metadata.

## Decisions

### 1. Split metadata preparation from question-time document access
Metadata generation and synchronization should happen before serving requests, not during individual question turns. This allows the system to inspect the data directory, parse newly added SOP files, infer metadata, and persist the updated index without violating the runtime rule that SOP content must not be accessed before explicit `readFile(...)` calls during question answering.

Alternatives considered:
- Generate metadata lazily inside the answer loop: rejected because it would mix initialization concerns into question-time file access and blur the explicit-read contract.
- Keep metadata manual: rejected because it fails the future-proofing goal.

### 2. Use `document_metadata.json` as the sole routing source of truth
After synchronization, the runtime router should only rely on the metadata file for:
- the valid filename set,
- file-level routing context,
- and candidate selection input for the LLM router.

This means removing:
- hard-coded SOP ids,
- fixed routing hints,
- document-specific boosts,
- and assumptions about the current corpus size.

Alternatives considered:
- Keep metadata plus code-side boosts as a hybrid: rejected because it still couples routing correctness to the current corpus.

### 3. Auto-generate metadata from parsed HTML content
For a newly discovered SOP file, the system should:
- parse visible text and title from HTML,
- derive a stable `document_id`,
- infer department from content,
- infer key topics from title and visible text,
- and merge the generated entry into `document_metadata.json`.

Inference should be heuristic and deterministic enough for startup use. It does not need to be perfect, but it must eliminate the need for code edits when a new SOP appears.

Alternatives considered:
- Require an LLM to generate metadata at startup: rejected because it adds network dependency and operational variability to a local synchronization path.
- Require metadata sidecars per SOP file: rejected because the user explicitly wants automatic discovery.

### 4. Keep LLM routing, but constrain it to synchronized metadata
At question time, the router should:
- load synchronized metadata,
- provide metadata and the user question to the LLM,
- accept one or more explicit filenames from the LLM,
- validate those filenames strictly against metadata,
- then call `readFile(filename)` only for validated selections.

This preserves flexibility for new documents while maintaining strict file safety.

Alternatives considered:
- Replace LLM routing with deterministic metadata ranking: rejected because the current direction already uses LLM-based file selection and the user wants metadata-driven extensibility, not rule re-hardcoding.

### 5. Preserve post-read chunking and evidence extraction
Chunking, evidence scoring, neighbor expansion, and synthesis should remain downstream of explicit file reads. This preserves the current constraint that no SOP body text is available to the agent before `readFile(...)` is called for selected files.

Alternatives considered:
- Precompute a question-time corpus chunk index from all SOP content: rejected because it weakens the explicit-read-first runtime model.

## Risks / Trade-offs

- [Metadata inference may misclassify department or key topics for some new SOPs] → Mitigation: keep inference transparent, deterministic, and covered by tests against representative HTML inputs.
- [Startup synchronization adds latency before the service is ready] → Mitigation: the corpus is small, and synchronization happens once before serving requests.
- [Metadata drift may still occur if files are renamed or deleted] → Mitigation: synchronization should reconcile additions and updates against the current directory contents and rewrite the metadata file accordingly.
- [Routing quality may degrade temporarily if generated metadata is sparse] → Mitigation: infer both department and key topics from title plus visible text, and keep the LLM router free to interpret the full synchronized metadata context.

## Migration Plan

1. Introduce a startup metadata synchronization module inside the Phase 3 backend/runtime.
2. Remove hard-coded routing constants and document-specific scoring logic from the agent.
3. Switch runtime routing to synchronized metadata plus LLM file selection.
4. Keep explicit filename validation and existing tool guardrails unchanged.
5. Add tests for:
   - new SOP discovery,
   - metadata file persistence,
   - routing to newly added metadata-driven files,
   - and question-time compliance with explicit `readFile(...)` constraints.

Rollback is straightforward: restore the previous routing logic and stop rewriting metadata automatically, while preserving the existing `/v3` surface.

## Open Questions

- Whether synchronization should remove metadata entries for deleted SOP files immediately or retain them until explicitly cleaned.
- Whether metadata inference should normalize departments to a fixed taxonomy or allow free-form inferred labels.
- Whether the runtime should expose any diagnostics indicating that metadata was auto-generated or refreshed at startup.

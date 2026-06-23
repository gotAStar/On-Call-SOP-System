## ADDED Requirements

### Requirement: Broad questions MUST expand a too-narrow LLM file selection before SOP reads
The system MUST add a routing guardrail so that when `is_broad_question(question)` is true and the validated LLM selection contains only one file, the final SOP read set is expanded with `1-2` additional fallback heuristic files before any SOP body content is read.

#### Scenario: Broad question with one-file LLM selection
- **WHEN** the question is classified as broad and the validated LLM routing result contains exactly one file
- **THEN** the system MUST merge in `1-2` additional explicit files from the deterministic metadata fallback routing path before reading SOP body content

### Requirement: Narrow questions MUST NOT be expanded by the broad-question guardrail
The system MUST keep focused single-file routing unchanged for non-broad questions when the validated LLM selection already contains one file.

#### Scenario: Focused question with one-file LLM selection
- **WHEN** the question is not classified as broad and the validated LLM routing result contains exactly one file
- **THEN** the system MUST keep that single validated file as the final SOP read set unless the normal fallback path is separately triggered by router failure

### Requirement: Guardrail expansion MUST preserve validation, deduplication, and bounded read size
The system MUST validate all guardrail-added files against metadata, MUST avoid duplicates, and MUST preserve the existing maximum allowed SOP read count.

#### Scenario: Merge broad-question fallback candidates safely
- **WHEN** the system expands a broad-question LLM selection with fallback metadata candidates
- **THEN** it MUST add only metadata-valid filenames, MUST skip duplicates, and MUST cap the final SOP read set at the existing maximum

### Requirement: Guardrail expansion MUST remain metadata-first and file-read-first
The system MUST perform the broad-question expansion step using metadata-derived fallback routing only, and it MUST NOT read any SOP body text before the final merged file set is determined.

#### Scenario: Expand before any SOP body read
- **WHEN** the system needs to supplement a broad-question one-file LLM selection
- **THEN** it MUST determine the additional file names from metadata-only fallback routing before any selected SOP body file is read

### Requirement: Tool traces MUST still show metadata read first and then the merged SOP reads
The system MUST preserve the existing tool trace behavior after guardrail expansion.

#### Scenario: Broad-question trace with expanded files
- **WHEN** the system expands a broad-question LLM selection with fallback files
- **THEN** the tool trace MUST still show `readFile("document_metadata.json")` first and then the explicit merged SOP file reads used for the answer

## ADDED Requirements

### Requirement: Route document discovery from metadata before reading SOP content
The system MUST use `F:\USC\2026Summer\Intern_China\MoonShot\Development\data\document_metadata.json` as the startup routing helper for identifying likely SOP filenames before the Agent reads any SOP body content.

#### Scenario: Choose a single candidate file from metadata
- **WHEN** metadata-derived routing indicates a narrow question with a clear high-confidence domain match
- **THEN** the system MUST select one explicit candidate filename before reading SOP body text

#### Scenario: Choose a small multi-file candidate set from metadata
- **WHEN** metadata-derived routing indicates a broad or cross-domain question and one file is insufficient
- **THEN** the system MUST choose a small candidate file set of at most 3 explicit filenames before reading SOP body text

### Requirement: Do not preload corpus body text or precomputed corpus chunks for Agent evidence
The system MUST NOT make full SOP body text or precomputed SOP chunk text available to the Agent before explicit `readFile(filename)` calls for the selected files.

#### Scenario: Restrict startup Agent evidence state
- **WHEN** the Phase 3 service initializes
- **THEN** the Agent-visible evidence state MUST exclude preloaded SOP full text and MUST exclude precomputed corpus chunk text

### Requirement: Read only explicit filenames for selected files
The system MUST call `readFile(fname: string)` only with explicit filenames selected by the routing workflow and MUST keep directory listing and wildcard access disallowed.

#### Scenario: Read one selected SOP file
- **WHEN** routing selects a single candidate filename for the current question
- **THEN** the system MUST call `readFile(...)` with that explicit filename before using any SOP body content

#### Scenario: Reject wildcard and directory access
- **WHEN** the Agent attempts to use a directory name, wildcard pattern, or path traversal string
- **THEN** the system MUST reject that request and MUST NOT reveal directory contents

### Requirement: Chunk only after reading the selected file content
The system MUST parse HTML, normalize text, and build chunks in memory only after `readFile(filename)` returns the content of a selected SOP file.

#### Scenario: Build chunks after file read
- **WHEN** the system reads a selected SOP file through `readFile(filename)`
- **THEN** the system MUST parse the returned HTML into visible text and create in-memory chunks from that returned content only

### Requirement: Synthesize grounded answers from post-read chunk evidence
The system MUST score chunks within the read file contents, optionally expand neighboring chunks, and synthesize the final answer from those grounded chunks.

#### Scenario: Answer from focused post-read evidence
- **WHEN** post-read chunk evidence strongly supports one selected file
- **THEN** the system MUST synthesize the answer from chunks extracted after reading that file

#### Scenario: Answer from broad post-read evidence
- **WHEN** post-read chunk evidence is distributed across multiple selected files
- **THEN** the system MUST synthesize the answer from chunks extracted after reading the selected 2-3 relevant files

### Requirement: Preserve visible tool traces for metadata and SOP reads
The system MUST show the metadata read and the selected file reads in the tool trace for the answer turn.

#### Scenario: Display strict workflow trace
- **WHEN** the system answers a Phase 3 question
- **THEN** the tool trace MUST show the metadata read first and then the explicit selected filename reads used for the answer

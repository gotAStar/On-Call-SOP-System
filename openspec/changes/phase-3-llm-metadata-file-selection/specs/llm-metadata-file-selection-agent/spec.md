## ADDED Requirements

### Requirement: Use metadata content and the user prompt for LLM-driven file selection
The system MUST read `document_metadata.json` first and MUST provide the metadata content together with the current user prompt to the routing model before selecting SOP files to read.

#### Scenario: Metadata-first routing context
- **WHEN** the agent receives a Phase 3 user question
- **THEN** the system MUST read `document_metadata.json` before any SOP file body is read and MUST use that metadata content plus the user prompt as routing context for file selection

### Requirement: LLM file selection MUST produce explicit filenames only
The system MUST require the routing model to return one or more explicit filenames drawn from the metadata file and MUST NOT allow the model to select directories, wildcard patterns, or filenames outside the validated metadata set.

#### Scenario: Valid explicit file selection
- **WHEN** the routing model returns one or more filenames for the current question
- **THEN** the system MUST accept only explicit filenames that exist in `document_metadata.json` and MUST reject any directory, wildcard, traversal, or unknown filename output

### Requirement: Validated LLM selection MUST drive the SOP read set
The system MUST use the validated routing-model file selection as the primary SOP read set before downstream parsing and chunking, and it MUST support both single-file and multi-file selection within the existing bounded workflow.

#### Scenario: Focused question selects one file
- **WHEN** the routing model determines that one SOP file is sufficient for the current question
- **THEN** the system MUST read that one validated filename and continue the existing post-read evidence workflow from that file

#### Scenario: Broader question selects multiple files
- **WHEN** the routing model determines that more than one SOP file is needed for the current question
- **THEN** the system MUST read the validated selected filenames, up to the existing bounded maximum, and continue the existing post-read evidence workflow across those files

### Requirement: File selection failure MUST fall back safely
The system MUST provide a deterministic fallback selection path if the routing model is unavailable, returns malformed output, or returns no valid filenames after validation.

#### Scenario: Router output is invalid or unavailable
- **WHEN** the routing model call fails or its output cannot be validated into at least one usable filename
- **THEN** the system MUST fall back to a deterministic metadata-based file selection path that still chooses explicit validated filenames before any SOP body read

### Requirement: Post-selection evidence workflow MUST remain file-read-first
The system MUST keep the existing downstream logic after file selection: read the chosen SOP files, parse visible text, normalize it, chunk in memory, score chunks, optionally expand neighbors, and synthesize grounded answers from those post-read chunks only.

#### Scenario: Preserve downstream grounded workflow
- **WHEN** the system has a validated final file selection
- **THEN** it MUST perform parsing, chunking, chunk scoring, neighbor expansion, and answer synthesis only after reading those selected files

### Requirement: Tool traces MUST preserve metadata-first visibility
The system MUST continue to show the metadata read first and the selected SOP file reads afterward in the tool trace for the answer turn.

#### Scenario: Visible routing and read trace
- **WHEN** the system answers a Phase 3 question using LLM-driven file selection or fallback selection
- **THEN** the tool trace MUST show `readFile("document_metadata.json")` before the selected SOP file reads used for the answer

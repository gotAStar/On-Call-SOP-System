## ADDED Requirements

### Requirement: Phase 3 SHALL synchronize metadata with the SOP directory before serving requests
Before the Phase 3 service begins handling chat requests, it SHALL verify that `document_metadata.json` is synchronized with the SOP HTML files present in the data directory.

#### Scenario: Metadata is already synchronized
- **WHEN** the Phase 3 service starts
- **AND** every SOP HTML file in the data directory already has a current metadata entry
- **THEN** the service SHALL load the metadata file as the routing source of truth
- **AND** it SHALL begin serving requests without requiring manual metadata edits

#### Scenario: New SOP file is detected at startup
- **WHEN** the Phase 3 service starts
- **AND** an SOP HTML file exists in the data directory without a corresponding metadata entry
- **THEN** the service SHALL detect the new file before serving requests
- **AND** it SHALL generate and persist a metadata entry for that file

### Requirement: The system SHALL generate metadata automatically for newly discovered SOP files
When a new SOP HTML file is detected during synchronization, the system SHALL parse the file, extract visible text and title, infer department and key topics from content, and append or update the corresponding metadata entry without requiring manual code changes.

#### Scenario: Metadata is generated from HTML content
- **WHEN** a new SOP HTML file is discovered during startup synchronization
- **THEN** the system SHALL parse the HTML file
- **AND** it SHALL extract the document title and visible text
- **AND** it SHALL infer department and key topics from the parsed content
- **AND** it SHALL write the generated metadata into `document_metadata.json`

#### Scenario: Existing metadata entry is refreshed
- **WHEN** a known SOP HTML file is reprocessed during synchronization
- **THEN** the system SHALL update the corresponding metadata entry when generated values have changed
- **AND** it SHALL persist the refreshed metadata file

### Requirement: Runtime routing SHALL use synchronized metadata as the only routing source of truth
During question answering, the runtime SHALL use synchronized `document_metadata.json` as the only source of valid filenames and file-level routing context.

#### Scenario: Routing does not depend on hard-coded corpus assumptions
- **WHEN** the runtime selects files for a user question
- **THEN** it SHALL NOT depend on hard-coded SOP ids, fixed routing hints, document-specific boosts, or assumptions about the current corpus size
- **AND** it SHALL rely on synchronized metadata for valid filenames and routing context

#### Scenario: LLM router receives metadata context
- **WHEN** the runtime is choosing which files to read for a user question
- **THEN** it SHALL provide the synchronized metadata and the user question to the LLM router
- **AND** it SHALL use the router output only after validating filenames against metadata

### Requirement: SOP content SHALL remain inaccessible until explicit runtime file reads
During question answering, SOP body content SHALL NOT be used until the agent explicitly calls `readFile(filename)` for validated selected files.

#### Scenario: Runtime reads metadata before SOP bodies
- **WHEN** the agent begins answering a user question
- **THEN** it MAY read synchronized metadata for routing
- **AND** it SHALL NOT access SOP body content before an explicit `readFile(filename)` call for a selected file

#### Scenario: Chunking happens only after selected files are read
- **WHEN** the router has selected one or more filenames and the agent has read those files explicitly
- **THEN** chunking, evidence extraction, and answer synthesis SHALL occur only on the content of the explicitly read files
- **AND** the runtime SHALL NOT use preloaded SOP body text or precomputed corpus chunks before those file reads

### Requirement: Tool access constraints SHALL remain unchanged
The Phase 3 agent SHALL continue enforcing explicit filename-only file access through `readFile(fname)` without directory listing or wildcard access.

#### Scenario: Runtime preserves file-access restrictions
- **WHEN** the agent selects files for a question
- **THEN** it SHALL call `readFile(fname)` only with explicit validated filenames
- **AND** it SHALL continue rejecting directory listing, wildcard patterns, and invalid filenames

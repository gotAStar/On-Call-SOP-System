## ADDED Requirements

### Requirement: Ingest SOP HTML documents
The system MUST accept SOP HTML documents and make them searchable through the phase-1 keyword search index.

#### Scenario: Ingest a document
- **WHEN** a client submits a valid document id and HTML payload
- **THEN** the system MUST store the document metadata and index the searchable content

### Requirement: Search visible document text
The system MUST search only the visible HTML text of each SOP document and MUST exclude script content from indexing and search results.

#### Scenario: Ignore script-only terms
- **WHEN** a query term appears only inside a script tag
- **THEN** the system MUST return no result for that term

### Requirement: Support keyword queries
The system MUST support keyword search over the phase-1 corpus and return documents containing matching terms.

#### Scenario: Match a backend keyword
- **WHEN** a user searches for `OOM`
- **THEN** the system MUST return the document `sop-001`

#### Scenario: Match a common operational term
- **WHEN** a user searches for `故障`
- **THEN** the system MUST return all matching SOP documents ranked by relevance

### Requirement: Support literal symbol search
The system MUST support literal search for punctuation and symbol queries after HTML decoding.

#### Scenario: Match a symbol query
- **WHEN** a user searches for `&`
- **THEN** the system MUST return documents containing the literal `&` character in visible text

### Requirement: Rank results by relevance
The system MUST rank keyword search results by relevance using lexical signals.

#### Scenario: Prefer stronger matches
- **WHEN** multiple documents match the query `CDN`
- **THEN** the system MUST rank the documents with stronger relevance higher in the results list

### Requirement: Return search snippets
The system MUST return a short snippet that shows the matched context for each search result.

#### Scenario: Provide a snippet
- **WHEN** a search result is returned
- **THEN** the system MUST include a snippet derived from the matching visible text

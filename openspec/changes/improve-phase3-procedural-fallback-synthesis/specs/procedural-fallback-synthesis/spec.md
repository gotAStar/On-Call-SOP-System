## ADDED Requirements

### Requirement: Broad multi-file fallback answers SHALL use procedural synthesis
When the Phase 3 answer pipeline selects more than one file for a broad procedural question and the system uses fallback answer generation, the system SHALL run a procedural synthesis stage after chunk extraction and before returning the final answer.

#### Scenario: Broad multi-file fallback question activates procedural synthesis
- **WHEN** the selected answer sources contain more than one file
- **AND** the question is broad or workflow-oriented
- **AND** the system is using fallback answer generation
- **THEN** the system SHALL synthesize the extracted evidence into one procedural fallback answer before returning the response

#### Scenario: Single-file focused question keeps existing behavior
- **WHEN** the selected answer sources contain only one file
- **THEN** the system SHALL keep the existing single-file answer path unchanged

### Requirement: Procedural fallback synthesis SHALL organize evidence by incident-handling role
The procedural fallback synthesis stage SHALL reorganize grounded extracted evidence into operational roles such as incident classification, immediate action, diagnosis, escalation, recovery, verification, and follow-up instead of preserving raw retrieval order.

#### Scenario: Fallback answer is organized by procedure
- **WHEN** procedural fallback synthesis runs
- **THEN** the answer SHALL be organized as a step-by-step incident-handling workflow
- **AND** it SHALL not primarily mirror chunk retrieval order

### Requirement: Procedural fallback synthesis SHALL avoid stitched file presentation
The procedural fallback answer body SHALL NOT present source files or raw chunk labels as procedural steps.

#### Scenario: File labels are not exposed as steps
- **WHEN** a procedural fallback answer is returned
- **THEN** the answer body SHALL NOT include file-by-file step markers such as `文件: sop-004.html`
- **AND** the answer body SHALL NOT be structured primarily as separate source-file blocks

### Requirement: Procedural fallback synthesis SHALL handle divergent evidence as explicit branches
When selected evidence from multiple files describes different incident branches, the fallback synthesis SHALL either produce a shared top-level workflow with branch-specific substeps or explicitly state conditional branches instead of randomly mixing unrelated steps.

#### Scenario: Divergent incident branches are expressed conditionally
- **WHEN** multiple selected files contribute evidence from different incident branches
- **THEN** the system SHALL organize shared workflow steps first
- **AND** it SHALL express branch-specific actions as explicit conditional substeps or separate branch guidance

### Requirement: Procedural fallback synthesis SHALL preserve grounding and sources
The procedural fallback synthesis stage SHALL use only the selected extracted evidence as grounding and SHALL preserve separate source attribution outside the answer body.

#### Scenario: Procedural fallback answer remains grounded and keeps sources
- **WHEN** the system returns a procedural fallback answer
- **THEN** the answer content SHALL be derived only from the extracted selected evidence
- **AND** the response SHALL still include the underlying selected source files separately from the procedural answer body

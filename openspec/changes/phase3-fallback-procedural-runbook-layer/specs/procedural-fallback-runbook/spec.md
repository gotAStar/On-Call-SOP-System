## ADDED Requirements

### Requirement: Broad multi-file fallback answers SHALL be rendered as one procedural runbook
When the Phase 3 fallback path answers a broad question using evidence from multiple already selected files, the system SHALL transform that grounded evidence into one coherent operational workflow instead of presenting file-by-file or retrieval-ordered snippets.

#### Scenario: Broad multi-file fallback produces one ordered workflow
- **WHEN** a broad question reaches the fallback answer generation path
- **AND** the selected grounded evidence comes from more than one file
- **THEN** the answer body SHALL be rendered as one procedural workflow
- **AND** it SHALL NOT present steps grouped by retrieval order or by individual source file

### Requirement: Fallback synthesis SHALL organize evidence by operational role
The fallback runbook synthesis layer SHALL reorganize already extracted evidence into operational roles so the answer remains actionable even when the normal synthesis path is unavailable.

#### Scenario: Evidence is mapped into runbook roles
- **WHEN** the fallback synthesis layer receives grounded evidence blocks for a broad multi-file question
- **THEN** it SHALL organize supported instructions into roles including classification, immediate_action, diagnosis, escalation, recovery, verification, and follow_up
- **AND** it SHALL use those roles to render the answer body in a procedural order

### Requirement: Divergent multi-file evidence SHALL be merged with explicit conditional branches
If different selected files contribute different diagnosis or recovery subflows, the fallback synthesis layer SHALL merge the shared workflow and render branch-specific steps as explicit conditional branches rather than randomly concatenating those chunks.

#### Scenario: Different files contribute different subflows
- **WHEN** grounded evidence from multiple selected files supports different operational branches
- **THEN** the fallback answer SHALL include a shared top-level workflow
- **AND** it SHALL render branch-specific steps as explicit conditions or branch sections

### Requirement: Fallback answer bodies SHALL omit file labels and raw chunk formatting
The fallback answer body SHALL not expose file-label scaffolding or raw evidence-block formatting to the user.

#### Scenario: File labels are suppressed in the answer body
- **WHEN** the fallback runbook answer is rendered
- **THEN** the answer body SHALL NOT contain labels such as `文件:` or `Source file:`
- **AND** it SHALL NOT include raw chunk-block formatting copied from evidence assembly

### Requirement: Fallback runbook synthesis SHALL preserve the existing evidence boundary
The fallback runbook synthesis layer SHALL only transform already selected grounded evidence and SHALL NOT re-decide routing or read additional files.

#### Scenario: Fallback synthesis does not alter file selection
- **WHEN** the fallback synthesis layer is invoked
- **THEN** it SHALL use only the evidence derived from files that were already selected and explicitly read
- **AND** it SHALL NOT perform new routing, candidate expansion, or file-read decisions

### Requirement: Single-file and normal synthesis behavior SHALL remain unchanged
This change SHALL only affect the broad multi-file fallback path and SHALL leave single-file answers and the normal multi-file synthesis path unchanged.

#### Scenario: Single-file fallback stays unchanged
- **WHEN** fallback answer generation runs for a single selected file
- **THEN** the existing single-file fallback behavior SHALL remain unchanged

#### Scenario: Normal multi-file synthesis stays unchanged
- **WHEN** the normal multi-file synthesis path succeeds
- **THEN** the system SHALL continue using that path without applying the fallback procedural runbook transformation

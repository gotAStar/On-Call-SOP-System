## ADDED Requirements

### Requirement: Multi-file answers SHALL use a dedicated mixture step
When the Phase 3 answer pipeline selects more than one file for the final answer, the system SHALL run a dedicated mixture step after chunk extraction and before final answer generation.

#### Scenario: Multi-file question activates mixture step
- **WHEN** the selected answer sources contain more than one file
- **THEN** the system SHALL run a post-extraction mixture step over the relevant extracted chunks
- **AND** the mixture step SHALL execute before final answer synthesis

#### Scenario: Single-file question skips mixture step
- **WHEN** the selected answer sources contain only one file
- **THEN** the system SHALL keep the existing single-file answer path unchanged

### Requirement: The mixture step SHALL operate only on grounded extracted evidence
The multi-file mixture step SHALL use only the extracted chunks from the selected files and SHALL NOT introduce unsupported procedures outside the grounded evidence set.

#### Scenario: Mixture uses extracted chunks only
- **WHEN** the multi-file mixture step runs
- **THEN** it SHALL receive only relevant extracted chunk evidence from the selected files
- **AND** it SHALL preserve grounding to those extracted chunks

### Requirement: Multi-file mixture output SHALL be a coherent procedural answer
The multi-file mixture step SHALL combine evidence from multiple files into one detailed, step-by-step operational procedure instead of returning file-by-file chunk concatenation.

#### Scenario: Mixed answer is procedural rather than stitched
- **WHEN** the system answers a broad question with multiple selected files
- **THEN** the final answer SHALL be organized as one coherent procedure
- **AND** it SHALL not primarily present the response as separate file blocks or random chunk combinations

#### Scenario: Mixed answer keeps source attribution
- **WHEN** the system produces a mixed multi-file answer
- **THEN** it SHALL still return the underlying source file references separately from the procedural answer body

### Requirement: The mixture step SHALL use the LLM for multi-file synthesis
The system SHALL use the configured LLM to synthesize a detailed organic mixture across the selected files when the multi-file mixture step is triggered.

#### Scenario: LLM receives multi-file evidence for synthesis
- **WHEN** the mixture step is triggered
- **THEN** the system SHALL pass the selected multi-file chunk evidence to the LLM
- **AND** the LLM SHALL be instructed to return detailed procedural guidance derived from the combined evidence

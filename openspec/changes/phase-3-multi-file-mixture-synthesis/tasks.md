## 1. Multi-File Mixture Branch

- [x] 1.1 Add a dedicated multi-file answer branch in the Phase 3 agent that activates only when more than one file is selected
- [x] 1.2 Keep the existing single-file answer flow unchanged when exactly one file is selected
- [x] 1.3 Prepare a filtered multi-file chunk evidence payload after chunk extraction and file decision

## 2. LLM Mixture Synthesis

- [x] 2.1 Add an LLM-driven mixture helper or synthesizer for multi-file extracted chunk evidence
- [x] 2.2 Prompt the LLM to return one coherent step-by-step procedure rather than file-by-file chunk concatenation
- [x] 2.3 Preserve grounding by passing only selected extracted chunk evidence into the mixture step
- [x] 2.4 Preserve existing `sources` reporting for the selected files after multi-file synthesis

## 3. Verification

- [x] 3.1 Add tests confirming the mixture step triggers only for multi-file answers
- [x] 3.2 Add tests confirming single-file answers do not use the mixture step
- [x] 3.3 Add tests confirming multi-file answers still preserve source attribution
- [x] 3.4 Manually verify a representative broad question such as `P0 故障的响应流程是什么？` returns a more coherent procedural answer

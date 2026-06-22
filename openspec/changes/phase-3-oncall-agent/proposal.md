## Why

Phase 1 and Phase 2 can return relevant SOPs, but Phase 3 needs to turn retrieval into a grounded On-Call assistant that answers operational questions through dialogue. We need this now so the project can progress from search-only workflows to an Agent that locates the right SOP evidence, shows its tool usage, and returns actionable procedures.

## What Changes

- Add a phase-3 On-Call assistant implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.
- Add a chat page at `GET /v3` and a chat API for sending user questions and receiving grounded answers.
- Add an Agent orchestration loop that answers questions using SOP files under `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.
- Add a single allowed Agent tool, `readFile(fname: string) -> string`, with strict filename-only access to the data directory.
- Add routing and retrieval support that uses `document_metadata.json`, parsed SOP text, and optional chunk state to choose one file or multiple files.
- Add chunk-based evidence extraction so the assistant summarizes the most relevant procedure sections instead of whole documents blindly.
- Add visible tool-call traces in the response flow so users can inspect how the Agent selected and read files.
- Add tests for tool restrictions, routing behavior, single-file answers, multi-file synthesis, and local end-to-end chat behavior.

## Capabilities

### New Capabilities
- `oncall-agent`: Conversational On-Call assistant behavior that routes to relevant SOP files, reads explicit filenames only, shows tool traces, and returns grounded operational procedures.

### Modified Capabilities

## Impact

- Affects the phase-3 implementation under `F:\USC\2026Summer\Intern_China\MoonShot\Development\v3`.
- Introduces a new chat page at `/v3` and a phase-3 chat API.
- Uses the shared corpus in `F:\USC\2026Summer\Intern_China\MoonShot\Development\data` plus `document_metadata.json`.
- Adds agent orchestration, tool-guard logic, conversation state handling, and optional chunk preprocessing.
- Reuses and extends parsing, metadata, and retrieval patterns established in phases 1 and 2.

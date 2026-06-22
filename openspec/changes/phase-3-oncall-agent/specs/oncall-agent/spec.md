## ADDED Requirements

### Requirement: Serve a phase-3 On-Call assistant interface
The system MUST expose a phase-3 chat interface and chat API under the `/v3` route prefix so users can ask On-Call questions and receive grounded responses.

#### Scenario: Render the phase-3 chat page
- **WHEN** a user opens `GET /v3`
- **THEN** the system MUST return a chat page that supports message input, conversation history, and tool-trace rendering

#### Scenario: Return a structured chat response
- **WHEN** a client sends a phase-3 chat request
- **THEN** the system MUST return an assistant answer together with the tool-call trace for that turn

### Requirement: Restrict the Agent to explicit file reads in the data directory
The system MUST enforce that the Agent can use only `readFile(fname: string) -> string` and MUST restrict that tool to explicit filenames inside `F:\USC\2026Summer\Intern_China\MoonShot\Development\data`.

#### Scenario: Read a valid SOP file
- **WHEN** the Agent requests `readFile("sop-002.html")`
- **THEN** the system MUST return the contents of `sop-002.html` from the data directory

#### Scenario: Reject directory listing or wildcard access
- **WHEN** the Agent attempts to read a directory name, a wildcard pattern, or a path outside the data directory
- **THEN** the system MUST reject the request and MUST NOT reveal directory contents

### Requirement: Route On-Call questions to relevant SOP evidence
The system MUST use `document_metadata.json` together with parsed SOP content to identify relevant files or chunks before generating an answer.

#### Scenario: Route a database replication delay question
- **WHEN** the user asks `数据库主从延迟超过30秒怎么处理？`
- **THEN** the system MUST identify `sop-002.html` as relevant evidence and use it to produce the answer

#### Scenario: Route a security incident question
- **WHEN** the user asks `怀疑有人入侵了系统`
- **THEN** the system MUST identify `sop-005.html` as relevant evidence and use it to produce the answer

### Requirement: Support both single-file and multi-file grounded answers
The system MUST decide from retrieved evidence whether a question should be answered from one file or from multiple files and MUST synthesize the final response accordingly.

#### Scenario: Answer from a single SOP
- **WHEN** the retrieved evidence for `服务 OOM 了怎么办？` is concentrated in `sop-001.html`
- **THEN** the system MUST answer from `sop-001.html` and provide troubleshooting and mitigation guidance

#### Scenario: Synthesize across multiple SOPs
- **WHEN** the user asks `P0 故障的响应流程是什么？`
- **THEN** the system MUST combine relevant evidence from multiple SOP files and return a unified response workflow

### Requirement: Show the Agent tool-call process in the conversation
The system MUST expose the Agent's file-read actions in the conversation flow for each answer.

#### Scenario: Display metadata and SOP reads
- **WHEN** the Agent reads `document_metadata.json` and then reads `sop-002.html`
- **THEN** the response for that turn MUST include those tool calls in order

### Requirement: Preserve conversation history for follow-up turns
The system MUST retain conversation history per session so follow-up questions can reuse prior discussion context while remaining grounded in file evidence.

#### Scenario: Continue a chat session
- **WHEN** a user sends a follow-up question in the same chat session
- **THEN** the system MUST include the prior conversation history in the phase-3 conversation state for that session

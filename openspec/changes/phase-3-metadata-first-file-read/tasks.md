## 1. Startup State Refactor

- [x] 1.1 Remove preloaded SOP full-text loading from the Phase 3 Agent startup path
- [x] 1.2 Remove corpus-wide precomputed chunk text from the Phase 3 Agent evidence path
- [x] 1.3 Keep only `document_metadata.json` and non-body routing helpers in startup Agent state
- [x] 1.4 Preserve the existing `gpt-5.4-mini` default model wiring while refactoring the evidence workflow

## 2. Metadata-First Routing

- [x] 2.1 Refactor Phase 3 routing to infer candidate filenames from `document_metadata.json` before reading SOP body content
- [x] 2.2 Default to one candidate file when routing confidence is high and the question scope is narrow
- [x] 2.3 Expand to 2-3 candidate files only for broad or cross-domain questions when one-file routing confidence is insufficient
- [x] 2.4 Keep directory listing and wildcard access unavailable throughout the routing flow

## 3. File-Read-First Evidence Extraction

- [x] 3.1 Ensure `readFile(filename)` is called before any HTML parsing for the selected SOP files
- [x] 3.2 Parse visible text from the returned HTML content after `readFile(filename)` returns
- [x] 3.3 Normalize the returned visible text for scoring and answer synthesis
- [x] 3.4 Generate chunks in memory only from the selected file contents after they are read
- [x] 3.5 Score chunks within the read file contents only
- [x] 3.6 Support optional neighbor-chunk expansion after chunk scoring

## 4. Grounded Answer Path

- [x] 4.1 Build the answer evidence set from post-read chunks only
- [x] 4.2 Preserve one-file grounded answers when post-read evidence strongly supports a focused single-file response
- [x] 4.3 Preserve multi-file grounded synthesis when post-read evidence is distributed across multiple selected files
- [x] 4.4 Keep tool traces showing metadata read first and selected file reads afterward

## 5. Backend and UI Integration

- [x] 5.1 Keep the existing `/v3` page and chat API behavior compatible with the stricter workflow
- [x] 5.2 Update any backend orchestration code that still depends on preloaded SOP text or global chunk state
- [x] 5.3 Update any frontend trace or source rendering if needed to match the refactored workflow

## 6. Verification

- [x] 6.1 Add unit tests that fail if startup Agent state contains preloaded SOP body text
- [x] 6.2 Add unit tests that fail if corpus-wide precomputed chunk text remains in the Agent evidence path
- [x] 6.3 Add unit tests for metadata-first routing and post-read chunk generation
- [x] 6.4 Add an integration test verifying that `鏁版嵁搴撲富浠庡欢杩熻秴杩?0绉掓€庝箞澶勭悊锛焋 routes to `sop-002.html` and returns handling steps
- [x] 6.5 Add an integration test verifying that `鏈嶅姟 OOM 浜嗘€庝箞鍔烇紵` routes to `sop-001.html` and returns troubleshooting guidance
- [x] 6.6 Add an integration test verifying that `鎬€鐤戞湁浜哄叆渚典簡绯荤粺` routes to `sop-005.html` and returns a security incident response flow
- [x] 6.7 Add an integration test verifying that `鎺ㄨ崘缁撴灉璐ㄩ噺涓嬮檷浜哷 routes to `sop-008.html` and returns investigation directions
- [x] 6.8 Add an integration test verifying that `P0 鏁呴殰鐨勫搷搴旀祦绋嬫槸浠€涔堬紵` triggers multi-file synthesis and returns a grounded cross-SOP workflow
- [x] 6.9 Manually verify that `/v3` still works and that tool traces match the metadata-first, file-read-first sequence

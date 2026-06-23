from __future__ import annotations

import os
import sys
from pathlib import Path
import json
import tempfile
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import threading
import unittest

ROOT = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\v3")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.agent import (  # noqa: E402
    DEFAULT_DATA_DIR,
    DEFAULT_METADATA_PATH,
    FileSelectionResult,
    FileTool,
    OpenAIFileSelector,
    PhaseThreeAgent,
    load_metadata,
    load_metadata_from_text,
    parse_document,
    split_into_chunks,
)
from backend.server import create_server  # noqa: E402


class StubFileSelector:
    def __init__(
        self,
        files: list[str] | None = None,
        *,
        enabled: bool = True,
        reason: str = "stub",
        error: Exception | None = None,
    ) -> None:
        self._files = files or []
        self._enabled = enabled
        self._reason = reason
        self._error = error

    @property
    def enabled(self) -> bool:
        return self._enabled

    def select_files(self, question: str, metadata_text: str) -> FileSelectionResult:
        if self._error is not None:
            raise self._error
        return FileSelectionResult(files=list(self._files), reason=self._reason)


class StubSynthesizer:
    def __init__(self, label: str) -> None:
        self.label = label
        self.calls: list[dict] = []

    def synthesize(self, question: str, evidence_blocks, history, source_filenames):
        self.calls.append(
            {
                "question": question,
                "evidence_blocks": list(evidence_blocks),
                "history": list(history),
                "source_filenames": list(source_filenames),
            }
        )
        return f"{self.label}:{','.join(source_filenames)}", self.label


def write_test_html(path: Path, title: str, body: str) -> None:
    path.write_text(
        (
            "<!doctype html><html><head>"
            f"<title>{title}</title>"
            "</head><body>"
            f"<h1>{title}</h1><main><p>{body}</p></main>"
            "</body></html>"
        ),
        encoding="utf-8",
    )


class MetadataAndChunkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        cls.file_tool = FileTool(DEFAULT_DATA_DIR)
        cls.metadata = load_metadata(DEFAULT_METADATA_PATH)

    def test_metadata_loads_by_document_id(self):
        self.assertIn("sop-005", self.metadata)
        self.assertEqual(self.metadata["sop-005"].department, "安全团队")
        self.assertIn("SQL注入攻击", "".join(self.metadata["sop-005"].key_topics))

    def test_parse_document_keeps_filename_and_department(self):
        metadata = self.metadata["sop-008"]
        html = self.file_tool.read_file(metadata.file)
        document = parse_document("sop-008", html, metadata)
        self.assertEqual(document.filename, "sop-008.html")
        self.assertEqual(document.department, "AI & 算法")
        self.assertIn("推荐系统", document.plain_text)

    def test_chunk_creation_links_neighbors(self):
        metadata = self.metadata["sop-001"]
        html = self.file_tool.read_file(metadata.file)
        document = parse_document("sop-001", html, metadata)
        chunks = split_into_chunks(document)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertIsNone(chunks[0].previous_chunk_id)
        self.assertEqual(chunks[0].next_chunk_id, chunks[1].chunk_id)


class FileToolTests(unittest.TestCase):
    def setUp(self):
        self.tool = FileTool(DEFAULT_DATA_DIR)

    def test_read_valid_file(self):
        content = self.tool.read_file("sop-002.html")
        self.assertIn("SOP", content)

    def test_reject_wildcard(self):
        with self.assertRaises(ValueError):
            self.tool.read_file("*.html")

    def test_reject_path_traversal(self):
        with self.assertRaises(ValueError):
            self.tool.read_file("..\\secret.txt")


class RouterOutputTests(unittest.TestCase):
    def test_parse_valid_structured_router_output(self):
        result = OpenAIFileSelector.parse_selection_output(
            '{"files":["sop-002.html"],"reason":"数据库问题"}'
        )
        self.assertEqual(result.files, ["sop-002.html"])
        self.assertEqual(result.reason, "数据库问题")

    def test_parse_router_output_from_code_fence(self):
        result = OpenAIFileSelector.parse_selection_output(
            '```json\n{"files":["sop-004.html","sop-001.html"],"reason":"P0流程"}\n```'
        )
        self.assertEqual(result.files, ["sop-004.html", "sop-001.html"])


class AgentStartupTests(unittest.TestCase):
    def test_startup_state_does_not_preload_sop_body_text(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        self.assertFalse(hasattr(agent, "documents"))
        self.assertFalse(hasattr(agent, "metadata"))
        self.assertEqual(agent.metadata_filename, "document_metadata.json")

    def test_startup_state_does_not_precompute_corpus_chunks(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        self.assertFalse(hasattr(agent, "chunks"))
        self.assertFalse(hasattr(agent, "chunk_by_id"))
        self.assertEqual(agent.sessions, {})


class MetadataSyncTests(unittest.TestCase):
    def test_startup_sync_discovers_new_files_and_persists_metadata(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            metadata_path = data_dir / "document_metadata.json"
            write_test_html(
                data_dir / "known-security.html",
                "信息安全 On-Call SOP",
                "适用范围：信息安全团队值班人员。场景一：SQL注入攻击。场景二：数据泄露事件。",
            )
            write_test_html(
                data_dir / "new-network.html",
                "网络与CDN On-Call SOP",
                "适用范围：网络团队值班人员。场景一：DNS解析异常。场景二：CDN节点故障。",
            )
            metadata_path.write_text(
                json.dumps(
                    [
                        {
                            "file": "known-security.html",
                            "document_id": "known-security",
                            "department": "旧团队",
                            "key_topics": ["旧主题"],
                        }
                    ],
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            PhaseThreeAgent(data_dir, metadata_path, file_selector=StubFileSelector(enabled=False))

            metadata = load_metadata(metadata_path)
            self.assertIn("known-security", metadata)
            self.assertIn("new-network", metadata)
            self.assertEqual(metadata["known-security"].department, "安全团队")
            self.assertEqual(metadata["new-network"].department, "网络 & CDN")
            self.assertIn("SQL注入攻击", "".join(metadata["known-security"].key_topics))
            self.assertIn("DNS解析异常", "".join(metadata["new-network"].key_topics))

            persisted = json.loads(metadata_path.read_text(encoding="utf-8"))
            by_file = {item["file"]: item for item in persisted}
            self.assertIn("title", by_file["new-network.html"])
            self.assertIn("aliases", by_file["new-network.html"])
            self.assertIn("intent_tags", by_file["new-network.html"])

    def test_fallback_routing_can_select_new_non_sop_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            metadata_path = data_dir / "document_metadata.json"
            write_test_html(
                data_dir / "alpha-security.html",
                "信息安全 On-Call SOP",
                "适用范围：信息安全团队值班人员。场景一：SQL注入攻击。场景二：数据泄露事件。",
            )
            write_test_html(
                data_dir / "beta-data.html",
                "数据平台 On-Call SOP",
                "适用范围：数据平台值班人员。场景一：离线任务失败。场景二：Flink任务异常。",
            )
            metadata_path.write_text("[]", encoding="utf-8")

            agent = PhaseThreeAgent(
                data_dir,
                metadata_path,
                file_selector=StubFileSelector(error=RuntimeError("router offline")),
            )
            metadata_text = metadata_path.read_text(encoding="utf-8")
            metadata = load_metadata(metadata_path)

            selection = agent.select_route("怀疑有人入侵了系统", metadata_text, metadata)

            self.assertEqual(selection.mode, "fallback")
            self.assertEqual(selection.filenames, ["alpha-security.html"])

    def test_unknown_department_falls_back_to_clean_title_topics(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_dir = Path(tmpdir)
            metadata_path = data_dir / "document_metadata.json"
            write_test_html(
                data_dir / "payment-guide.html",
                "支付平台 On-Call SOP",
                "适用范围：支付平台值班人员。场景一：支付网关超时。场景二：订单状态回调失败。",
            )
            metadata_path.write_text("[]", encoding="utf-8")

            PhaseThreeAgent(data_dir, metadata_path, file_selector=StubFileSelector(enabled=False))
            metadata = load_metadata(metadata_path)
            record = metadata["payment-guide"]

            self.assertEqual(record.department, "支付平台")
            self.assertIn("支付平台", record.key_topics)


class RoutingAndAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_force_fallback = os.environ.get("PHASE3_FORCE_FALLBACK")
        os.environ["PHASE3_FORCE_FALLBACK"] = "1"
        cls.metadata = load_metadata(DEFAULT_METADATA_PATH)
        cls.metadata_text = Path(DEFAULT_METADATA_PATH).read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        if cls.previous_force_fallback is None:
            os.environ.pop("PHASE3_FORCE_FALLBACK", None)
        else:
            os.environ["PHASE3_FORCE_FALLBACK"] = cls.previous_force_fallback

    def test_valid_llm_selected_files_are_validated(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-002.html"]),
        )
        selection = agent.select_route(
            "数据库主从延迟超过30秒怎么处理？",
            self.metadata_text,
            self.metadata,
        )
        self.assertEqual(selection.mode, "llm")
        self.assertEqual(selection.filenames, ["sop-002.html"])

    def test_broad_question_single_llm_file_expands_with_fallback_candidates(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html"]),
        )
        selection = agent.select_route(
            "P0 故障的响应流程是什么？",
            self.metadata_text,
            self.metadata,
        )
        self.assertEqual(selection.mode, "llm")
        self.assertGreaterEqual(len(selection.filenames), 2)
        self.assertIn("sop-004.html", selection.filenames)

    def test_narrow_question_single_llm_file_does_not_expand(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-001.html"]),
        )
        selection = agent.select_route(
            "服务 OOM 了怎么办？",
            self.metadata_text,
            self.metadata,
        )
        self.assertEqual(selection.mode, "llm")
        self.assertEqual(selection.filenames, ["sop-001.html"])

    def test_broad_question_guardrail_deduplicates_files_after_merge(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html"]),
        )
        selection = agent.select_route(
            "P0 故障的响应流程是什么？",
            self.metadata_text,
            self.metadata,
        )
        self.assertEqual(len(selection.filenames), len(set(selection.filenames)))
        self.assertLessEqual(len(selection.filenames), 3)

    def test_invalid_llm_selection_falls_back(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["*.html"]),
        )
        selection = agent.select_route(
            "服务 OOM 了怎么办？",
            self.metadata_text,
            self.metadata,
        )
        self.assertEqual(selection.mode, "fallback")
        self.assertEqual(selection.filenames, ["sop-001.html"])

    def test_selector_failure_falls_back(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(error=RuntimeError("router offline")),
        )
        selection = agent.select_route(
            "怀疑有人入侵了系统",
            self.metadata_text,
            self.metadata,
        )
        self.assertEqual(selection.mode, "fallback")
        self.assertEqual(selection.filenames, ["sop-005.html"])

    def test_validate_selected_filenames_rejects_unknown_names(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        with self.assertRaises(ValueError):
            agent.validate_selected_filenames(["unknown.html"], self.metadata)

    def test_metadata_read_happens_before_validated_sop_reads(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-001.html"]),
        )
        trace = []
        metadata_text = agent.read_metadata_text_with_trace(trace)
        metadata = load_metadata_from_text(metadata_text)
        selection = agent.select_route("服务 OOM 了怎么办？", metadata_text, metadata)
        tool_calls = [event.input for event in trace if event.type == "tool_call"]
        self.assertEqual(tool_calls, ["document_metadata.json"])
        self.assertEqual(selection.filenames, ["sop-001.html"])

    def test_fallback_routing_prefers_database_sop_from_metadata(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        routed = agent.route_documents("数据库主从延迟超过30秒怎么处理？", self.metadata, self.metadata_text)
        self.assertEqual(routed[0].document_id, "sop-002")

    def test_fallback_routing_expands_to_multiple_candidates_for_broad_question(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        routed = agent.route_documents("P0 故障的响应流程是什么？", self.metadata, self.metadata_text)
        filenames = [item.file for item in routed]
        self.assertGreaterEqual(len(filenames), 2)
        self.assertIn("sop-004.html", filenames)

    def test_single_file_answer_uses_llm_selected_file(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-002.html"]),
        )
        response = agent.answer("数据库主从延迟超过30秒怎么处理？")
        self.assertEqual(response.sources[0]["filename"], "sop-002.html")
        self.assertRegex(response.answer, r"主从|复制|延迟|SHOW SLAVE STATUS")
        self.assertEqual(
            [event.input for event in response.tool_trace if event.type == "tool_call"][:2],
            ["document_metadata.json", "sop-002.html"],
        )

    def test_multi_file_answer_uses_llm_selected_files(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html", "sop-001.html"]),
        )
        response = agent.answer("P0 故障的响应流程是什么？")
        filenames = [item["filename"] for item in response.sources]
        self.assertGreaterEqual(len(filenames), 2)
        self.assertIn("sop-004.html", filenames)
        self.assertRegex(response.answer, r"P0|响应|升级|联动|告警")

    def test_multi_file_answers_use_mixture_step_only(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html", "sop-001.html"]),
        )
        single_stub = StubSynthesizer("single")
        multi_stub = StubSynthesizer("multi")
        agent.ai_synthesizer = single_stub
        agent.multi_file_synthesizer = multi_stub

        response = agent.answer("P0 鏁呴殰鐨勫搷搴旀祦绋嬫槸浠€涔堬紵")

        self.assertEqual(len(single_stub.calls), 0)
        self.assertEqual(len(multi_stub.calls), 1)
        self.assertEqual(response.mode, "openai-multi-file")
        self.assertTrue(response.answer.startswith("multi:"))

    def test_single_file_answers_skip_mixture_step(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-002.html"]),
        )
        single_stub = StubSynthesizer("single")
        multi_stub = StubSynthesizer("multi")
        agent.ai_synthesizer = single_stub
        agent.multi_file_synthesizer = multi_stub

        response = agent.answer("鏁版嵁搴撲富浠庡欢杩熻秴杩?0绉掓€庝箞澶勭悊锛?")

        self.assertEqual(len(single_stub.calls), 1)
        self.assertEqual(len(multi_stub.calls), 0)
        self.assertEqual(response.mode, "openai")
        self.assertTrue(response.answer.startswith("single:"))

    def test_multi_file_answers_preserve_sources_after_mixture(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html", "sop-001.html"]),
        )
        agent.ai_synthesizer = StubSynthesizer("single")
        agent.multi_file_synthesizer = StubSynthesizer("multi")

        response = agent.answer("P0 鏁呴殰鐨勫搷搴旀祦绋嬫槸浠€涔堬紵")

        filenames = [item["filename"] for item in response.sources]
        self.assertGreaterEqual(len(filenames), 2)
        self.assertIn("sop-004.html", filenames)
        self.assertIn("sop-001.html", filenames)

    def test_broad_multi_file_fallback_answers_are_procedural(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html", "sop-001.html"]),
        )
        agent.multi_file_synthesizer = StubSynthesizer("multi-fail")
        agent.multi_file_synthesizer.synthesize = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("fallback"))  # type: ignore[method-assign]

        response = agent.answer("P0 故障的响应流程是什么？")

        self.assertEqual(response.mode, "fallback-procedural")
        self.assertIn("立即处置：", response.answer)
        self.assertIn("排查步骤：", response.answer)
        self.assertIn("升级/联动：", response.answer)

    def test_procedural_fallback_answer_body_omits_file_labels(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html", "sop-001.html"]),
        )
        agent.multi_file_synthesizer = StubSynthesizer("multi-fail")
        agent.multi_file_synthesizer.synthesize = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("fallback"))  # type: ignore[method-assign]

        response = agent.answer("P0 故障的响应流程是什么？")

        self.assertNotIn("文件:", response.answer)
        self.assertNotIn("Source file:", response.answer)
        self.assertIn("sop-004.html", [item["filename"] for item in response.sources])

    def test_procedural_fallback_uses_conditional_branches_for_divergent_evidence(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html", "sop-001.html"]),
        )
        agent.multi_file_synthesizer = StubSynthesizer("multi-fail")
        agent.multi_file_synthesizer.synthesize = lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("fallback"))  # type: ignore[method-assign]

        response = agent.answer("P0 故障的响应流程是什么？")

        self.assertIn("条件分支：", response.answer)
        self.assertRegex(response.answer, r"如果问题主要落在 .* 对应的故障域")

    def test_fallback_security_answer_routes_to_sop_005(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        response = agent.answer("怀疑有人入侵了系统")
        self.assertEqual(response.sources[0]["filename"], "sop-005.html")
        self.assertRegex(response.answer, r"入侵|安全|隔离|告警")

    def test_fallback_recommendation_answer_routes_to_sop_008(self):
        agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        response = agent.answer("推荐结果质量下降了")
        self.assertEqual(response.sources[0]["filename"], "sop-008.html")
        self.assertRegex(response.answer, r"推荐|模型|GPU|效果")
 
    def test_broad_question_single_llm_file_answer_expands_to_multiple_sources(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-004.html"]),
        )
        response = agent.answer("P0 故障的响应流程是什么？")
        filenames = [item["filename"] for item in response.sources]
        self.assertGreaterEqual(len(filenames), 2)
        self.assertIn("sop-004.html", filenames)
        self.assertEqual(
            [event.input for event in response.tool_trace if event.type == "tool_call"][0],
            "document_metadata.json",
        )

    def test_session_summaries_include_retained_chat(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-002.html"]),
        )
        response = agent.answer("数据库主从延迟超过30秒怎么处理？")
        summaries = agent.list_session_summaries()
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].session_id, response.session_id)
        self.assertGreaterEqual(summaries[0].turn_count, 2)

    def test_session_detail_returns_full_history_and_latest_trace(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-001.html"]),
        )
        response = agent.answer("服务 OOM 了怎么办？")
        agent.answer("还有什么排查建议？", session_id=response.session_id)
        detail = agent.get_session_detail(response.session_id)
        self.assertIsNotNone(detail)
        assert detail is not None
        self.assertEqual(detail.session_id, response.session_id)
        self.assertGreaterEqual(len(detail.history), 4)
        self.assertGreaterEqual(len(detail.latest_tool_trace), 1)

    def test_multiple_assistant_turns_keep_their_own_tool_traces(self):
        agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-002.html"]),
        )
        first = agent.answer("数据库主从延迟超过30秒怎么处理？")
        second = agent.answer("还有什么排查建议？", session_id=first.session_id)
        history = agent.get_session_history(first.session_id)

        assistant_turns = [turn for turn in history if turn.role == "assistant"]
        self.assertEqual(len(assistant_turns), 2)
        self.assertGreaterEqual(len(assistant_turns[0].tool_trace), 1)
        self.assertGreaterEqual(len(assistant_turns[1].tool_trace), 1)
        self.assertNotEqual(id(assistant_turns[0].tool_trace), id(assistant_turns[1].tool_trace))
        self.assertEqual(assistant_turns[0].content, first.answer)
        self.assertEqual(assistant_turns[1].content, second.answer)


class ChatHistoryApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_force_fallback = os.environ.get("PHASE3_FORCE_FALLBACK")
        os.environ["PHASE3_FORCE_FALLBACK"] = "1"
        cls.agent = PhaseThreeAgent(
            DEFAULT_DATA_DIR,
            DEFAULT_METADATA_PATH,
            file_selector=StubFileSelector(["sop-002.html"]),
        )
        cls.server = create_server(host="127.0.0.1", port=0, agent=cls.agent)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        host, port = cls.server.server_address
        cls.base_url = f"http://{host}:{port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        if cls.previous_force_fallback is None:
            os.environ.pop("PHASE3_FORCE_FALLBACK", None)
        else:
            os.environ["PHASE3_FORCE_FALLBACK"] = cls.previous_force_fallback

    def fetch_json(self, path: str, *, method: str = "GET", payload: dict | None = None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        request = Request(f"{self.base_url}{path}", data=data, method=method, headers=headers)
        with urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))

    def fetch_stream_events(self, path: str, *, payload: dict) -> list[dict]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(
            f"{self.base_url}{path}",
            data=data,
            method="POST",
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        with urlopen(request, timeout=15) as response:
            body = response.read().decode("utf-8")
        return [json.loads(line) for line in body.splitlines() if line.strip()]

    def test_history_list_and_detail_endpoints_return_retained_session(self):
        chat = self.fetch_json(
            "/v3/chat",
            method="POST",
            payload={"message": "数据库主从延迟超过30秒怎么处理？"},
        )
        listing = self.fetch_json("/v3/history")
        self.assertTrue(any(item["sessionId"] == chat["sessionId"] for item in listing["sessions"]))

        detail = self.fetch_json(f"/v3/history/{chat['sessionId']}")
        self.assertEqual(detail["sessionId"], chat["sessionId"])
        self.assertGreaterEqual(len(detail["history"]), 2)
        self.assertGreaterEqual(len(detail["toolTrace"]), 1)

    def test_unknown_history_session_returns_not_found(self):
        request = Request(f"{self.base_url}/v3/history/unknown-session", method="GET")
        with self.assertRaises(HTTPError) as context:
            urlopen(request, timeout=15)
        self.assertEqual(context.exception.code, 404)

    def test_stream_endpoint_emits_events_in_chronological_order(self):
        events = self.fetch_stream_events(
            "/v3/chat/stream",
            payload={"message": "数据库主从延迟超过30秒怎么处理？"},
        )
        event_types = [event["type"] for event in events]
        self.assertGreaterEqual(len(events), 5)
        self.assertEqual(event_types[0], "turn_started")
        self.assertIn("tool_call", event_types)
        self.assertIn("tool_result", event_types)
        self.assertIn("assistant_delta", event_types)
        self.assertIn("turn_completed", event_types)
        self.assertEqual(event_types[-1], "history_snapshot")

        first_tool_call = event_types.index("tool_call")
        first_tool_result = event_types.index("tool_result")
        first_delta = event_types.index("assistant_delta")
        turn_completed = event_types.index("turn_completed")

        self.assertLess(first_tool_call, first_tool_result)
        self.assertLess(first_tool_result, first_delta)
        self.assertLess(first_delta, turn_completed)

    def test_stream_completion_persists_history_with_matching_trace(self):
        events = self.fetch_stream_events(
            "/v3/chat/stream",
            payload={"message": "数据库主从延迟超过30秒怎么处理？"},
        )
        completed = next(event for event in events if event["type"] == "turn_completed")
        snapshot = next(event for event in events if event["type"] == "history_snapshot")
        assistant_turns = [turn for turn in snapshot["history"] if turn["role"] == "assistant"]

        self.assertGreaterEqual(len(assistant_turns), 1)
        self.assertEqual(assistant_turns[-1]["content"], completed["answer"])
        self.assertEqual(assistant_turns[-1]["toolTrace"], completed["toolTrace"])


if __name__ == "__main__":
    unittest.main()

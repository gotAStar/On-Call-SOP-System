from __future__ import annotations

import sys
from pathlib import Path
import unittest

ROOT = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\v3")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.agent import (  # noqa: E402
    DEFAULT_DATA_DIR,
    DEFAULT_METADATA_PATH,
    FileTool,
    PhaseThreeAgent,
    load_documents,
    load_metadata,
    split_into_chunks,
)


class MetadataAndChunkTests(unittest.TestCase):
    def test_metadata_loads_by_document_id(self):
        metadata = load_metadata(DEFAULT_METADATA_PATH)
        self.assertIn("sop-005", metadata)
        self.assertEqual(metadata["sop-005"].department, "安全团队")
        self.assertIn("入侵", "".join(metadata["sop-005"].key_topics))

    def test_document_joining_keeps_filename_and_department(self):
        documents = load_documents(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        document = documents["sop-008"]
        self.assertEqual(document.filename, "sop-008.html")
        self.assertEqual(document.department, "AI & 算法")
        self.assertIn("推荐", document.plain_text)

    def test_chunk_creation_links_neighbors(self):
        documents = load_documents(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)
        chunks = split_into_chunks(documents["sop-001"])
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


class RoutingAndAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = PhaseThreeAgent(DEFAULT_DATA_DIR, DEFAULT_METADATA_PATH)

    def test_routing_prefers_database_sop(self):
        routed = self.agent.route_documents("数据库主从延迟超过30秒怎么处理？")
        self.assertGreaterEqual(len(routed), 1)
        self.assertEqual(routed[0].id, "sop-002")

    def test_chunk_grouping_prefers_single_file_for_oom(self):
        matches = self.agent.retrieve_chunks("服务 OOM 了怎么办？")
        selected = self.agent.expand_neighbors(matches)
        filenames = self.agent.decide_files(selected)
        self.assertEqual(filenames[0], "sop-001.html")

    def test_chunk_grouping_uses_multiple_files_for_p0(self):
        matches = self.agent.retrieve_chunks("P0 故障的响应流程是什么？")
        selected = self.agent.expand_neighbors(matches)
        filenames = self.agent.decide_files(selected)
        self.assertGreaterEqual(len(filenames), 2)
        self.assertIn("sop-004.html", filenames)

    def test_single_file_answer_returns_trace_and_source(self):
        response = self.agent.answer("怀疑有人入侵了系统")
        self.assertEqual(response.sources[0]["filename"], "sop-005.html")
        self.assertGreaterEqual(len(response.tool_trace), 4)
        self.assertIn("document_metadata.json", [event.input for event in response.tool_trace])

    def test_multi_file_answer_for_p0(self):
        response = self.agent.answer("P0 故障的响应流程是什么？")
        self.assertGreaterEqual(len(response.sources), 2)
        self.assertIn("sop-004.html", [item["filename"] for item in response.sources])


if __name__ == "__main__":
    unittest.main()

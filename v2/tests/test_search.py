from __future__ import annotations

import sys
from pathlib import Path
import unittest

import numpy as np

ROOT = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\v2")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.search import (  # noqa: E402
    DEFAULT_DATA_DIR,
    DEFAULT_METADATA_PATH,
    DEFAULT_MODEL_CACHE_DIR,
    SearchCandidate,
    SemanticSearchEngine,
    extract_document,
    fuse_rrf,
    load_metadata,
)


class FakeEmbedder:
    def embed_documents(self, texts):
        vectors = []
        for index, text in enumerate(texts):
            score = 1.0 + index
            vectors.append(np.asarray([score, score / 2.0], dtype=np.float32))
        return vectors

    def embed_query(self, text):
        return np.asarray([1.0, 0.5], dtype=np.float32)


class FakeReranker:
    def __init__(self, scores=None):
        self._scores = scores or []

    def rerank(self, query, documents):
        if self._scores:
            return list(self._scores[: len(documents)])
        return list(range(len(documents)))


class SearchUnitTests(unittest.TestCase):
    def test_metadata_loads_by_document_id(self):
        metadata = load_metadata(DEFAULT_METADATA_PATH)
        self.assertIn("sop-005", metadata)
        self.assertEqual(metadata["sop-005"].department, "安全团队")
        self.assertIn("入侵检测", metadata["sop-005"].key_topics)

    def test_extract_document_joins_metadata(self):
        metadata = load_metadata(DEFAULT_METADATA_PATH)["sop-008"]
        html = (DEFAULT_DATA_DIR / "sop-008.html").read_text(encoding="utf-8", errors="ignore")
        document = extract_document("sop-008", html, metadata)
        self.assertEqual(document.department, "AI & 算法")
        self.assertIn("机器学习", document.semantic_text)
        self.assertIn("GPU集群", document.semantic_text)

    def test_rrf_fuses_candidates(self):
        bm25 = [
            SearchCandidate(id="sop-001", title="A", snippet="", department="后端服务", key_topics=[], bm25_rank=1),
            SearchCandidate(id="sop-004", title="B", snippet="", department="SRE", key_topics=[], bm25_rank=2),
        ]
        embedding = [
            SearchCandidate(id="sop-004", title="B", snippet="", department="SRE", key_topics=[], embedding_rank=1),
            SearchCandidate(id="sop-005", title="C", snippet="", department="安全团队", key_topics=[], embedding_rank=2),
        ]
        fused = fuse_rrf(bm25, embedding, limit=10)
        self.assertEqual(fused[0].id, "sop-004")
        self.assertEqual({item.id for item in fused}, {"sop-001", "sop-004", "sop-005"})

    def test_rerank_orchestration_uses_cross_encoder_scores(self):
        engine = SemanticSearchEngine(
            data_dir=DEFAULT_DATA_DIR,
            metadata_path=DEFAULT_METADATA_PATH,
            model_cache_dir=DEFAULT_MODEL_CACHE_DIR,
            embedder=FakeEmbedder(),
            reranker=FakeReranker(scores=[0.1, 2.5, 1.2]),
        )
        candidates = [
            SearchCandidate(id="sop-001", title=engine.documents["sop-001"].title, snippet="", department="后端服务", key_topics=[]),
            SearchCandidate(id="sop-004", title=engine.documents["sop-004"].title, snippet="", department="SRE", key_topics=[]),
            SearchCandidate(id="sop-005", title=engine.documents["sop-005"].title, snippet="", department="安全团队", key_topics=[]),
        ]
        reranked = engine._rerank_candidates("普通查询", candidates, [])
        self.assertEqual([item.id for item in reranked[:3]], ["sop-004", "sop-005", "sop-001"])


class SemanticSearchIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = SemanticSearchEngine(
            data_dir=DEFAULT_DATA_DIR,
            metadata_path=DEFAULT_METADATA_PATH,
            model_cache_dir=DEFAULT_MODEL_CACHE_DIR,
        )

    def test_server_down_query_returns_backend_and_sre_near_top(self):
        results = self.engine.search("服务器挂了")
        ids = [result.id for result in results]
        self.assertIn("sop-001", ids[:3])
        self.assertIn("sop-004", ids[:3])

    def test_hacker_attack_query_prefers_security(self):
        results = self.engine.search("黑客攻击")
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0].id, "sop-005")

    def test_machine_learning_issue_query_prefers_ai(self):
        results = self.engine.search("机器学习模型出问题")
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0].id, "sop-008")


if __name__ == "__main__":
    unittest.main()

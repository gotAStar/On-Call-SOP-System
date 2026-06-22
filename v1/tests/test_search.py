from __future__ import annotations

import sys
from pathlib import Path
import unittest

ROOT = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\v1")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.search import extract_document, load_default_index, normalize_text, tokenize  # noqa: E402


DATA_DIR = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\data")


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = load_default_index()

    def test_extract_document_ignores_script_content(self):
        html = (DATA_DIR / "sop-003.html").read_text(encoding="utf-8", errors="ignore")
        document = extract_document("sop-003", html)
        self.assertNotIn("replication", normalize_text(document.plain_text))
        self.assertNotIn("replication", normalize_text(document.html))

    def test_oom_search(self):
        results = self.index.search("OOM")
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0].id, "sop-001")

    def test_故障_search(self):
        results = self.index.search("故障")
        self.assertGreaterEqual(len(results), 1)
        self.assertIn("sop-003", [result.id for result in results])

    def test_replication_returns_empty(self):
        results = self.index.search("replication")
        self.assertEqual(results, [])

    def test_cdn_search(self):
        results = self.index.search("CDN")
        ids = [result.id for result in results]
        self.assertIn("sop-003", ids)
        self.assertIn("sop-010", ids)
        self.assertLess(ids.index("sop-003"), ids.index("sop-010"))

    def test_ampersand_literal_search(self):
        results = self.index.search("&")
        ids = [result.id for result in results]
        self.assertIn("sop-003", ids)
        self.assertIn("sop-010", ids)

    def test_tokenize_chinese_bigrams(self):
        tokens = tokenize("故障处理")
        self.assertIn("故障", tokens)
        self.assertIn("处理", tokens)


if __name__ == "__main__":
    unittest.main()

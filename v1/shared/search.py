from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import math
import re
from typing import Dict, List


DEFAULT_DATA_DIR = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\data")


@dataclass
class Document:
    id: str
    title: str
    html: str
    plain_text: str
    tokens: List[str]


@dataclass
class SearchResult:
    id: str
    title: str
    snippet: str
    score: float


class VisibleTextHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._text_parts: List[str] = []
        self._title_parts: List[str] = []
        self._tag_stack: List[str] = []
        self._skip_depth = 0
        self._capture_title = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        self._tag_stack.append(tag)
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        elif tag == "title":
            self._capture_title = True
        elif tag in {"p", "div", "br", "li", "section", "article", "header", "footer", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self._text_parts.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self._tag_stack:
            self._tag_stack.pop()
        if tag in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._capture_title = False
        elif tag in {"p", "div", "li", "section", "article", "header", "footer", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self._text_parts.append(" ")

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        text = unescape(data)
        if self._capture_title:
            self._title_parts.append(text)
        self._text_parts.append(text)

    def handle_entityref(self, name):
        self.handle_data(unescape(f"&{name};"))

    def handle_charref(self, name):
        self.handle_data(unescape(f"&#{name};"))

    @property
    def title(self) -> str:
        return normalize_whitespace("".join(self._title_parts))

    @property
    def text(self) -> str:
        return normalize_whitespace("".join(self._text_parts))


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    text = unescape(text)
    text = text.lower()
    return normalize_whitespace(text)


def tokenize(text: str) -> List[str]:
    normalized = normalize_text(text)
    if not normalized:
        return []
    tokens: List[str] = []
    ascii_buffer: List[str] = []
    cjk_buffer: List[str] = []

    def flush_ascii() -> None:
        if ascii_buffer:
            tokens.append("".join(ascii_buffer))
            ascii_buffer.clear()

    def flush_cjk() -> None:
        if not cjk_buffer:
            return
        run = "".join(cjk_buffer)
        if len(run) == 1:
            tokens.append(run)
        else:
            for idx in range(len(run) - 1):
                tokens.append(run[idx : idx + 2])
        cjk_buffer.clear()

    for ch in normalized:
        if ch.isascii() and (ch.isalnum() or ch in {"_", "-"}):
            flush_cjk()
            ascii_buffer.append(ch)
        elif "\u4e00" <= ch <= "\u9fff":
            flush_ascii()
            cjk_buffer.append(ch)
        else:
            flush_ascii()
            flush_cjk()
    flush_ascii()
    flush_cjk()
    return tokens


def extract_document(doc_id: str, html: str) -> Document:
    parser = VisibleTextHTMLParser()
    parser.feed(html)
    parser.close()
    title = parser.title or doc_id
    plain_text = parser.text
    tokens = tokenize(plain_text)
    return Document(
        id=doc_id,
        title=title,
        html=html,
        plain_text=plain_text,
        tokens=tokens,
    )


class SearchIndex:
    def __init__(self) -> None:
        self.documents: Dict[str, Document] = {}
        self.inverted_index: Dict[str, Dict[str, int]] = defaultdict(dict)
        self._raw_text_lower: Dict[str, str] = {}

    def upsert_document(self, doc_id: str, html: str) -> Document:
        if doc_id in self.documents:
            self._remove_document(doc_id)
        document = extract_document(doc_id, html)
        self.documents[doc_id] = document
        self._raw_text_lower[doc_id] = normalize_text(document.plain_text)

        freqs = Counter(document.tokens)
        for token, count in freqs.items():
            self.inverted_index[token][doc_id] = count
        return document

    def _remove_document(self, doc_id: str) -> None:
        old_doc = self.documents.pop(doc_id, None)
        self._raw_text_lower.pop(doc_id, None)
        if not old_doc:
            return
        for token in set(old_doc.tokens):
            posting = self.inverted_index.get(token)
            if posting and doc_id in posting:
                del posting[doc_id]
                if not posting:
                    del self.inverted_index[token]

    def load_corpus(self, data_dir: Path = DEFAULT_DATA_DIR) -> None:
        if not data_dir.exists():
            return
        for path in sorted(data_dir.glob("*.html")):
            doc_id = path.stem
            html = path.read_text(encoding="utf-8", errors="ignore")
            self.upsert_document(doc_id, html)

    def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        query = query or ""
        normalized_query = normalize_text(query)
        if not normalized_query:
            return []

        if self._is_literal_query(normalized_query):
            return self._literal_search(normalized_query, limit)

        query_tokens = tokenize(normalized_query)
        if not query_tokens:
            return self._literal_search(normalized_query, limit)

        candidates = self._candidate_docs(query_tokens)
        scored = [self._score_document(doc_id, query_tokens, normalized_query) for doc_id in candidates]
        scored = [item for item in scored if item is not None]
        scored.sort(key=lambda item: (-item.score, item.id))
        return scored[:limit]

    def _is_literal_query(self, normalized_query: str) -> bool:
        return not any(ch.isalnum() or ("\u4e00" <= ch <= "\u9fff") for ch in normalized_query)

    def _literal_search(self, normalized_query: str, limit: int) -> List[SearchResult]:
        matches: List[SearchResult] = []
        for doc_id, text in self._raw_text_lower.items():
            if normalized_query in text:
                doc = self.documents[doc_id]
                matches.append(
                    SearchResult(
                        id=doc.id,
                        title=doc.title,
                        snippet=make_snippet(doc.plain_text, normalized_query),
                        score=float(text.count(normalized_query)),
                    )
                )
        matches.sort(key=lambda item: (-item.score, item.id))
        return matches[:limit]

    def _candidate_docs(self, query_tokens: List[str]) -> List[str]:
        candidates = set()
        for token in query_tokens:
            posting = self.inverted_index.get(token)
            if posting:
                candidates.update(posting.keys())
        return sorted(candidates)

    def _score_document(self, doc_id: str, query_tokens: List[str], normalized_query: str) -> SearchResult | None:
        doc = self.documents.get(doc_id)
        if not doc:
            return None
        body_score = 0.0
        coverage = 0.0
        for token in query_tokens:
            posting = self.inverted_index.get(token)
            if posting and doc_id in posting:
                body_score += posting[doc_id]
                coverage += 1.0
        if body_score <= 0:
            return None

        title_norm = normalize_text(doc.title)
        title_score = 0.0
        if len(query_tokens) > 1:
            if all(token in title_norm for token in query_tokens):
                title_score = 0.75
            elif any(token in title_norm for token in query_tokens):
                title_score = 0.25
        elif normalized_query in title_norm:
            title_score = -0.75

        score = (math.log1p(body_score) * 0.7) + title_score + coverage
        return SearchResult(
            id=doc.id,
            title=doc.title,
            snippet=make_snippet(doc.plain_text, query_tokens[0] if query_tokens else normalized_query),
            score=round(score, 3),
        )


def make_snippet(text: str, needle: str, window: int = 60) -> str:
    normalized_text = normalize_text(text)
    normalized_needle = normalize_text(needle)
    if not normalized_text:
        return ""
    idx = normalized_text.find(normalized_needle)
    if idx < 0:
        tokens = tokenize(normalized_needle)
        if tokens:
            for token in tokens:
                idx = normalized_text.find(token)
                if idx >= 0:
                    normalized_needle = token
                    break
    if idx < 0:
        return text[: min(len(text), window)].strip()

    start = max(0, idx - window // 2)
    end = min(len(text), idx + len(needle) + window // 2)
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet = snippet + "..."
    return snippet


def load_default_index() -> SearchIndex:
    index = SearchIndex()
    index.load_corpus(DEFAULT_DATA_DIR)
    return index

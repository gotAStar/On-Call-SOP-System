from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import json
import math
import re
from typing import Dict, Iterable, List, Sequence

import numpy as np

try:
    from fastembed import TextEmbedding
    from fastembed.rerank.cross_encoder.text_cross_encoder import TextCrossEncoder
except ImportError as exc:  # pragma: no cover - exercised only in missing dependency setups
    TextEmbedding = None  # type: ignore[assignment]
    TextCrossEncoder = None  # type: ignore[assignment]
    FASTEMBED_IMPORT_ERROR = exc
else:  # pragma: no cover - import success path is environment-specific
    FASTEMBED_IMPORT_ERROR = None


DEFAULT_DATA_DIR = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\data")
DEFAULT_METADATA_PATH = DEFAULT_DATA_DIR / "document_metadata.json"
DEFAULT_MODEL_CACHE_DIR = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\v2\.model_cache")

EMBEDDING_MODEL_NAME = "BAAI/bge-small-zh-v1.5"
RERANKER_MODEL_NAME = "BAAI/bge-reranker-base"

BM25_TOP_K = 5
EMBEDDING_TOP_K = 5
FUSED_TOP_K = 10
FINAL_TOP_K = 3
RRF_K = 60


DEPARTMENT_PROFILES: Dict[str, dict[str, List[str]]] = {
    "后端服务": {
        "aliases": ["服务端", "后端", "服务器挂了", "服务挂了", "服务异常", "服务故障", "服务不可用", "接口超时", "服务降级"],
        "intent_tags": ["backend", "service_outage"],
    },
    "数据库 DBA": {
        "aliases": ["数据库", "DBA", "主从延迟", "慢查询", "连接池满", "数据恢复", "数据库故障"],
        "intent_tags": ["database"],
    },
    "前端": {
        "aliases": ["前端", "页面白屏", "页面异常", "浏览器兼容", "资源加载失败", "CDN资源", "性能劣化"],
        "intent_tags": ["frontend", "cdn"],
    },
    "SRE": {
        "aliases": ["运维", "基础设施", "服务器故障", "系统不可用", "故障响应", "服务恢复", "监控告警", "集群异常"],
        "intent_tags": ["sre", "service_outage", "infra"],
    },
    "安全团队": {
        "aliases": ["安全", "黑客攻击", "入侵", "入侵检测", "漏洞响应", "安全事件", "攻击处置", "DDoS防护"],
        "intent_tags": ["security"],
    },
    "数据平台": {
        "aliases": ["数据平台", "ETL失败", "数据管道故障", "Spark集群", "离线任务失败"],
        "intent_tags": ["data"],
    },
    "移动端": {
        "aliases": ["移动端", "App崩溃", "热修复", "推送服务", "客户端异常"],
        "intent_tags": ["mobile"],
    },
    "AI & 算法": {
        "aliases": ["AI", "算法", "机器学习", "模型出问题", "模型服务", "模型推理", "推荐质量下降", "GPU集群"],
        "intent_tags": ["ai_ml"],
    },
    "QA": {
        "aliases": ["测试", "测试环境故障", "自动化测试", "发版卡点", "回归测试"],
        "intent_tags": ["qa"],
    },
    "网络 & CDN": {
        "aliases": ["网络", "CDN节点故障", "DNS异常", "DDoS防护", "边缘节点", "网络攻击"],
        "intent_tags": ["network", "cdn", "security"],
    },
}


INTENT_EXPANSIONS: Dict[str, List[str]] = {
    "backend": ["后端服务", "服务端", "服务故障", "服务异常", "接口超时"],
    "service_outage": ["服务器挂了", "系统不可用", "服务不可用", "宕机", "故障恢复"],
    "sre": ["SRE", "运维", "基础设施", "监控告警", "故障响应", "服务恢复"],
    "security": ["安全团队", "黑客攻击", "安全事件", "入侵检测", "漏洞响应", "DDoS防护"],
    "ai_ml": ["AI 算法", "机器学习", "模型服务", "模型推理延迟", "推荐质量下降", "GPU 集群"],
    "frontend": ["前端", "页面白屏", "资源加载失败", "浏览器兼容"],
    "cdn": ["CDN", "DNS", "边缘节点", "网络异常"],
    "database": ["数据库", "主从延迟", "慢查询", "连接池满"],
    "data": ["数据平台", "数据管道故障", "ETL 失败", "Spark 集群"],
    "mobile": ["移动端", "App 崩溃", "热修复", "推送服务"],
    "qa": ["QA", "测试环境故障", "自动化测试", "发版卡点"],
    "infra": ["基础设施", "集群异常", "系统恢复", "容量规划"],
    "network": ["网络", "CDN", "DNS 异常", "网络攻击"],
}


@dataclass
class MetadataRecord:
    file: str
    document_id: str
    department: str
    key_topics: List[str]
    aliases: List[str] = field(default_factory=list)
    intent_tags: List[str] = field(default_factory=list)


@dataclass
class Document:
    id: str
    title: str
    html: str
    plain_text: str
    tokens: List[str]
    department: str
    key_topics: List[str]
    aliases: List[str]
    intent_tags: List[str]
    lexical_text: str
    semantic_text: str
    rerank_text: str
    embedding: np.ndarray | None = None


@dataclass
class SearchCandidate:
    id: str
    title: str
    snippet: str
    department: str
    key_topics: List[str]
    bm25_rank: int | None = None
    bm25_score: float = 0.0
    embedding_rank: int | None = None
    embedding_score: float = 0.0
    rrf_score: float = 0.0
    rerank_score: float = 0.0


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
        self._skip_depth = 0
        self._capture_title = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        elif tag == "title":
            self._capture_title = True
        elif tag in {"p", "div", "br", "li", "section", "article", "header", "footer", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self._text_parts.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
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
    return normalize_whitespace(unescape(text).lower())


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

    for char in normalized:
        if char.isascii() and (char.isalnum() or char in {"_", "-"}):
            flush_cjk()
            ascii_buffer.append(char)
        elif "\u4e00" <= char <= "\u9fff":
            flush_ascii()
            cjk_buffer.append(char)
        else:
            flush_ascii()
            flush_cjk()

    flush_ascii()
    flush_cjk()
    return tokens


def load_metadata(metadata_path: Path = DEFAULT_METADATA_PATH) -> Dict[str, MetadataRecord]:
    if not metadata_path.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_path}")

    raw = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata_by_id: Dict[str, MetadataRecord] = {}
    for item in raw:
        doc_id = item.get("document_id")
        department = item.get("department")
        key_topics = item.get("key_topics")
        if not doc_id or not department or not isinstance(key_topics, list):
            raise ValueError(f"Invalid metadata record: {item}")
        profile = DEPARTMENT_PROFILES.get(department, {"aliases": [], "intent_tags": []})
        metadata_by_id[doc_id] = MetadataRecord(
            file=item.get("file", f"{doc_id}.html"),
            document_id=doc_id,
            department=department,
            key_topics=[str(topic) for topic in key_topics],
            aliases=list(profile.get("aliases", [])),
            intent_tags=list(profile.get("intent_tags", [])),
        )
    return metadata_by_id


def build_lexical_text(title: str, plain_text: str, metadata: MetadataRecord) -> str:
    return normalize_whitespace(
        " ".join(
            [
                title,
                metadata.department,
                " ".join(metadata.key_topics),
                " ".join(metadata.aliases),
                plain_text,
            ]
        )
    )


def build_semantic_text(title: str, plain_text: str, metadata: MetadataRecord) -> str:
    body_excerpt = plain_text[:1600]
    return normalize_whitespace(
        "\n".join(
            [
                f"标题: {title}",
                f"部门: {metadata.department}",
                f"关键主题: {'；'.join(metadata.key_topics)}",
                f"相关别名: {'；'.join(metadata.aliases)}",
                f"正文: {body_excerpt}",
            ]
        )
    )


def build_rerank_text(title: str, plain_text: str, metadata: MetadataRecord) -> str:
    body_excerpt = plain_text[:1800]
    return normalize_whitespace(
        "\n".join(
            [
                title,
                metadata.department,
                "；".join(metadata.key_topics),
                "；".join(metadata.aliases),
                body_excerpt,
            ]
        )
    )


def extract_document(doc_id: str, html: str, metadata: MetadataRecord) -> Document:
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
        department=metadata.department,
        key_topics=list(metadata.key_topics),
        aliases=list(metadata.aliases),
        intent_tags=list(metadata.intent_tags),
        lexical_text=build_lexical_text(title, plain_text, metadata),
        semantic_text=build_semantic_text(title, plain_text, metadata),
        rerank_text=build_rerank_text(title, plain_text, metadata),
    )


class BM25Index:
    def __init__(self) -> None:
        self.term_frequencies: Dict[str, Counter[str]] = {}
        self.document_lengths: Dict[str, int] = {}
        self.document_frequencies: Counter[str] = Counter()
        self.postings: Dict[str, set[str]] = defaultdict(set)
        self._doc_count = 0
        self._avg_document_length = 0.0

    def add_document(self, doc_id: str, text: str) -> None:
        tokens = tokenize(text)
        frequencies = Counter(tokens)
        self.term_frequencies[doc_id] = frequencies
        self.document_lengths[doc_id] = sum(frequencies.values())
        self._doc_count = len(self.term_frequencies)
        self._avg_document_length = sum(self.document_lengths.values()) / max(self._doc_count, 1)

        for token in frequencies:
            self.document_frequencies[token] += 1
            self.postings[token].add(doc_id)

    def search(self, query_text: str, limit: int = BM25_TOP_K) -> List[tuple[str, float]]:
        query_terms = Counter(tokenize(query_text))
        if not query_terms:
            return []

        candidate_ids: set[str] = set()
        for term in query_terms:
            candidate_ids.update(self.postings.get(term, set()))

        if not candidate_ids:
            return []

        scores: List[tuple[str, float]] = []
        k1 = 1.5
        b = 0.75

        for doc_id in candidate_ids:
            term_freqs = self.term_frequencies[doc_id]
            document_length = self.document_lengths[doc_id]
            score = 0.0
            for term, weight in query_terms.items():
                tf = term_freqs.get(term, 0)
                if tf <= 0:
                    continue
                df = self.document_frequencies[term]
                idf = math.log(1 + (self._doc_count - df + 0.5) / (df + 0.5))
                denominator = tf + k1 * (1 - b + b * document_length / max(self._avg_document_length, 1.0))
                score += (idf * ((tf * (k1 + 1)) / denominator)) * weight
            if score > 0:
                scores.append((doc_id, score))

        scores.sort(key=lambda item: (-item[1], item[0]))
        return scores[:limit]


class DenseEmbedder:
    def __init__(
        self,
        model_name: str = EMBEDDING_MODEL_NAME,
        cache_dir: Path = DEFAULT_MODEL_CACHE_DIR,
    ) -> None:
        if FASTEMBED_IMPORT_ERROR is not None or TextEmbedding is None:
            raise RuntimeError(
                "Semantic search requires the `fastembed` package. Install it with "
                "`python -m pip install fastembed` before starting phase 2."
            ) from FASTEMBED_IMPORT_ERROR
        cache_dir.mkdir(parents=True, exist_ok=True)
        self.model = TextEmbedding(model_name=model_name, cache_dir=str(cache_dir))

    def embed_documents(self, texts: Sequence[str]) -> List[np.ndarray]:
        return [np.asarray(vector, dtype=np.float32) for vector in self.model.passage_embed(texts)]

    def embed_query(self, text: str) -> np.ndarray:
        return np.asarray(next(self.model.query_embed([text])), dtype=np.float32)


class CrossEncoderReranker:
    def __init__(
        self,
        model_name: str = RERANKER_MODEL_NAME,
        cache_dir: Path = DEFAULT_MODEL_CACHE_DIR,
    ) -> None:
        if FASTEMBED_IMPORT_ERROR is not None or TextCrossEncoder is None:
            raise RuntimeError(
                "Semantic reranking requires the `fastembed` package. Install it with "
                "`python -m pip install fastembed` before starting phase 2."
            ) from FASTEMBED_IMPORT_ERROR
        cache_dir.mkdir(parents=True, exist_ok=True)
        self.model = TextCrossEncoder(model_name=model_name, cache_dir=str(cache_dir))

    def rerank(self, query: str, documents: Sequence[str]) -> List[float]:
        if not documents:
            return []
        return [float(score) for score in self.model.rerank(query, documents)]


class SemanticSearchEngine:
    def __init__(
        self,
        data_dir: Path = DEFAULT_DATA_DIR,
        metadata_path: Path = DEFAULT_METADATA_PATH,
        model_cache_dir: Path = DEFAULT_MODEL_CACHE_DIR,
        embedder: DenseEmbedder | None = None,
        reranker: CrossEncoderReranker | None = None,
    ) -> None:
        self.data_dir = data_dir
        self.metadata_path = metadata_path
        self.model_cache_dir = model_cache_dir
        self.metadata_by_id = load_metadata(metadata_path)
        self.embedder = embedder or DenseEmbedder(cache_dir=model_cache_dir)
        self.reranker = reranker or CrossEncoderReranker(cache_dir=model_cache_dir)
        self.documents: Dict[str, Document] = {}
        self.bm25_index = BM25Index()
        self._load_corpus()

    def _load_corpus(self) -> None:
        texts_for_embeddings: List[str] = []
        docs_in_order: List[Document] = []

        for path in sorted(self.data_dir.glob("*.html")):
            doc_id = path.stem
            metadata = self.metadata_by_id.get(doc_id)
            if metadata is None:
                raise ValueError(f"Missing metadata for document: {doc_id}")
            html = path.read_text(encoding="utf-8", errors="ignore")
            document = extract_document(doc_id, html, metadata)
            self.documents[doc_id] = document
            self.bm25_index.add_document(doc_id, document.lexical_text)
            docs_in_order.append(document)
            texts_for_embeddings.append(document.semantic_text)

        embeddings = self.embedder.embed_documents(texts_for_embeddings)
        for document, embedding in zip(docs_in_order, embeddings):
            document.embedding = embedding

    def search(self, query: str, final_limit: int = FINAL_TOP_K) -> List[SearchResult]:
        normalized_query = normalize_text(query or "")
        if not query.strip():
            return []
        if not normalized_query:
            return []

        query_intents = detect_query_intents(query)
        expansions = expand_query(query_intents)

        with ThreadPoolExecutor(max_workers=2) as executor:
            bm25_future = executor.submit(self._bm25_candidates, query, expansions)
            embedding_future = executor.submit(self._embedding_candidates, query, expansions, query_intents)
            bm25_candidates = bm25_future.result()
            embedding_candidates = embedding_future.result()

        merged_candidates = fuse_rrf(bm25_candidates, embedding_candidates, limit=FUSED_TOP_K)
        reranked = self._rerank_candidates(query, merged_candidates, query_intents)

        results: List[SearchResult] = []
        for candidate in reranked[:final_limit]:
            results.append(
                SearchResult(
                    id=candidate.id,
                    title=candidate.title,
                    snippet=candidate.snippet,
                    score=round(sigmoid(candidate.rerank_score), 3),
                )
            )
        return results

    def _bm25_candidates(self, query: str, expansions: Sequence[str]) -> List[SearchCandidate]:
        query_text = " ".join(part for part in [query, *expansions] if part)
        ranked = self.bm25_index.search(query_text, limit=BM25_TOP_K)
        candidates: List[SearchCandidate] = []
        for rank, (doc_id, score) in enumerate(ranked, start=1):
            document = self.documents[doc_id]
            candidates.append(
                SearchCandidate(
                    id=doc_id,
                    title=document.title,
                    snippet=build_snippet(document, query, expansions),
                    department=document.department,
                    key_topics=list(document.key_topics),
                    bm25_rank=rank,
                    bm25_score=score,
                )
            )
        return candidates

    def _embedding_candidates(
        self,
        query: str,
        expansions: Sequence[str],
        query_intents: Sequence[str],
    ) -> List[SearchCandidate]:
        query_text = build_embedding_query(query, expansions)
        query_vector = self.embedder.embed_query(query_text)

        scored: List[tuple[str, float]] = []
        for document in self.documents.values():
            if document.embedding is None:
                continue
            similarity = cosine_similarity(query_vector, document.embedding)
            similarity += 0.08 * intent_overlap(query_intents, document.intent_tags)
            similarity += 0.015 * expansion_overlap(expansions, document.aliases + document.key_topics)
            scored.append((document.id, similarity))

        scored.sort(key=lambda item: (-item[1], item[0]))
        candidates: List[SearchCandidate] = []
        for rank, (doc_id, score) in enumerate(scored[:EMBEDDING_TOP_K], start=1):
            document = self.documents[doc_id]
            candidates.append(
                SearchCandidate(
                    id=doc_id,
                    title=document.title,
                    snippet=build_snippet(document, query, expansions),
                    department=document.department,
                    key_topics=list(document.key_topics),
                    embedding_rank=rank,
                    embedding_score=score,
                )
            )
        return candidates

    def _rerank_candidates(
        self,
        query: str,
        candidates: Sequence[SearchCandidate],
        query_intents: Sequence[str],
    ) -> List[SearchCandidate]:
        if not candidates:
            return []

        rerank_texts = [self.documents[candidate.id].rerank_text for candidate in candidates]
        raw_scores = self.reranker.rerank(query, rerank_texts)

        reranked: List[SearchCandidate] = []
        for candidate, raw_score in zip(candidates, raw_scores):
            document = self.documents[candidate.id]
            bonus = 0.8 * intent_overlap(query_intents, document.intent_tags)
            bonus += 0.05 * expansion_overlap(expand_query(query_intents), document.aliases + document.key_topics)
            reranked.append(
                SearchCandidate(
                    id=candidate.id,
                    title=candidate.title,
                    snippet=build_snippet(document, query, expand_query(query_intents)),
                    department=candidate.department,
                    key_topics=list(candidate.key_topics),
                    bm25_rank=candidate.bm25_rank,
                    bm25_score=candidate.bm25_score,
                    embedding_rank=candidate.embedding_rank,
                    embedding_score=candidate.embedding_score,
                    rrf_score=candidate.rrf_score,
                    rerank_score=raw_score + bonus,
                )
            )
        reranked.sort(key=lambda item: (-item.rerank_score, -item.rrf_score, item.id))
        return reranked


def detect_query_intents(query: str) -> List[str]:
    normalized = normalize_text(query)
    intents: List[str] = []

    outage_terms = ["挂了", "宕机", "崩了", "异常", "故障", "超时", "不可用", "中断"]
    service_terms = ["服务器", "服务", "系统", "接口", "后端"]
    if any(term in normalized for term in service_terms) and any(term in normalized for term in outage_terms):
        intents.extend(["backend", "service_outage", "sre"])

    if any(term in normalized for term in ["黑客", "攻击", "入侵", "漏洞", "被黑", "安全", "ddos"]):
        intents.append("security")

    model_terms = ["机器学习", "模型", "算法", "推理", "推荐", "gpu", "ai"]
    issue_terms = ["问题", "异常", "下降", "故障", "出问题", "延迟", "变慢"]
    if any(term in normalized for term in model_terms) and any(term in normalized for term in issue_terms):
        intents.append("ai_ml")

    if "白屏" in normalized or "前端" in normalized:
        intents.append("frontend")

    if "cdn" in normalized or "dns" in normalized or "网络" in normalized:
        intents.extend(["cdn", "network"])

    if "数据库" in normalized or "dba" in normalized:
        intents.append("database")

    if "etl" in normalized or "数据管道" in normalized or "spark" in normalized:
        intents.append("data")

    if "app" in normalized or "移动端" in normalized:
        intents.append("mobile")

    if "测试" in normalized or "qa" in normalized:
        intents.append("qa")

    seen = set()
    ordered: List[str] = []
    for intent in intents:
        if intent not in seen:
            ordered.append(intent)
            seen.add(intent)
    return ordered


def expand_query(intents: Sequence[str]) -> List[str]:
    terms: List[str] = []
    for intent in intents:
        terms.extend(INTENT_EXPANSIONS.get(intent, []))
    return list(dict.fromkeys(term for term in terms if term))


def build_embedding_query(query: str, expansions: Sequence[str]) -> str:
    if not expansions:
        return query
    return f"{query}\n相关意图: {'；'.join(expansions)}"


def fuse_rrf(
    bm25_candidates: Sequence[SearchCandidate],
    embedding_candidates: Sequence[SearchCandidate],
    limit: int = FUSED_TOP_K,
) -> List[SearchCandidate]:
    merged: Dict[str, SearchCandidate] = {}

    for candidate in bm25_candidates:
        merged[candidate.id] = SearchCandidate(
            id=candidate.id,
            title=candidate.title,
            snippet=candidate.snippet,
            department=candidate.department,
            key_topics=list(candidate.key_topics),
            bm25_rank=candidate.bm25_rank,
            bm25_score=candidate.bm25_score,
        )

    for candidate in embedding_candidates:
        existing = merged.get(candidate.id)
        if existing is None:
            merged[candidate.id] = SearchCandidate(
                id=candidate.id,
                title=candidate.title,
                snippet=candidate.snippet,
                department=candidate.department,
                key_topics=list(candidate.key_topics),
                embedding_rank=candidate.embedding_rank,
                embedding_score=candidate.embedding_score,
            )
        else:
            existing.embedding_rank = candidate.embedding_rank
            existing.embedding_score = candidate.embedding_score

    for candidate in merged.values():
        score = 0.0
        if candidate.bm25_rank is not None:
            score += 1.0 / (RRF_K + candidate.bm25_rank)
        if candidate.embedding_rank is not None:
            score += 1.0 / (RRF_K + candidate.embedding_rank)
        candidate.rrf_score = score

    ordered = sorted(merged.values(), key=lambda item: (-item.rrf_score, item.id))
    return ordered[:limit]


def intent_overlap(query_intents: Sequence[str], document_intents: Sequence[str]) -> int:
    return len(set(query_intents).intersection(document_intents))


def expansion_overlap(expansions: Sequence[str], fields: Sequence[str]) -> int:
    normalized_fields = normalize_text(" ".join(fields))
    matches = 0
    for expansion in expansions:
        if normalize_text(expansion) and normalize_text(expansion) in normalized_fields:
            matches += 1
    return matches


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    left_norm = float(np.linalg.norm(left))
    right_norm = float(np.linalg.norm(right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return float(np.dot(left, right) / (left_norm * right_norm))


def sigmoid(value: float) -> float:
    if value >= 0:
        exponent = math.exp(-value)
        return 1.0 / (1.0 + exponent)
    exponent = math.exp(value)
    return exponent / (1.0 + exponent)


def build_snippet(document: Document, query: str, expansions: Sequence[str]) -> str:
    needle = query
    normalized_text = normalize_text(document.plain_text)
    possible_needles = [query, *expansions, *document.key_topics, *document.aliases]

    for item in possible_needles:
        normalized_item = normalize_text(item)
        if normalized_item and normalized_item in normalized_text:
            needle = item
            break
        for token in tokenize(item):
            if token and token in normalized_text:
                needle = token
                break

    return make_snippet(document.plain_text, needle)


def make_snippet(text: str, needle: str, window: int = 96) -> str:
    normalized_text = normalize_text(text)
    normalized_needle = normalize_text(needle)
    if not normalized_text:
        return ""

    index = normalized_text.find(normalized_needle)
    if index < 0:
        for token in tokenize(normalized_needle):
            index = normalized_text.find(token)
            if index >= 0:
                normalized_needle = token
                break

    if index < 0:
        snippet = text[: min(len(text), window)].strip()
        return snippet + ("..." if len(text) > window else "")

    start = max(0, index - window // 2)
    end = min(len(text), index + len(needle) + window // 2)
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet += "..."
    return snippet


def load_default_engine() -> SemanticSearchEngine:
    return SemanticSearchEngine(
        data_dir=DEFAULT_DATA_DIR,
        metadata_path=DEFAULT_METADATA_PATH,
        model_cache_dir=DEFAULT_MODEL_CACHE_DIR,
    )

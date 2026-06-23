from __future__ import annotations

from dataclasses import dataclass, field
import json
import logging
import os
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import time
import uuid
from typing import Callable, Dict, List, Protocol, Sequence

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - dependency can be absent in some environments
    OpenAI = None  # type: ignore[assignment]


DEFAULT_DATA_DIR = Path(r"F:\USC\2026Summer\Intern_China\MoonShot\Development\data")
DEFAULT_METADATA_PATH = DEFAULT_DATA_DIR / "document_metadata.json"
DEFAULT_CHUNK_SIZE = 600
DEFAULT_CHUNK_OVERLAP = 100
MAX_ROUTE_FILES = 3
TOP_CHUNK_K = 5
TOP_SYNTHESIS_CHUNKS = 3
NEIGHBOR_WINDOW = 1
DEFAULT_MODEL_NAME = "gpt-5.4-mini"
DEFAULT_OPENAI_TIMEOUT_SECONDS = 15.0
DEFAULT_MULTI_FILE_OPENAI_TIMEOUT_SECONDS = 60.0
DEFAULT_SYSTEM_PROMPT = (
    "You are an On-Call assistant. Use only the provided grounded evidence and tool trace "
    "to answer. Return clear operational steps and do not invent unsupported procedures."
)
DEFAULT_ROUTER_SYSTEM_PROMPT = (
    "You are a file-routing assistant for an On-Call SOP agent. "
    "You only choose which filenames should be read next based on the metadata JSON and the user question. "
    "Return JSON only."
)


DEPARTMENT_PROFILES: Dict[str, dict[str, List[str]]] = {
    "后端服务": {
        "aliases": ["后端", "服务", "OOM", "服务超时", "降级", "故障分级", "接口超时", "服务挂了"],
        "intent_tags": ["backend", "service", "oom"],
    },
    "数据库DBA": {
        "aliases": ["数据库", "DBA", "主从延迟", "慢查询", "连接池", "数据恢复", "复制延迟"],
        "intent_tags": ["database"],
    },
    "前端": {
        "aliases": ["前端", "白屏", "CDN 资源", "兼容性", "性能劣化"],
        "intent_tags": ["frontend", "cdn"],
    },
    "SRE": {
        "aliases": ["SRE", "监控", "告警", "容量规划", "故障响应", "K8s", "集群问题", "War Room", "P0"],
        "intent_tags": ["sre", "infra", "incident"],
    },
    "安全团队": {
        "aliases": ["安全", "黑客攻击", "入侵", "漏洞响应", "安全事件", "DDoS"],
        "intent_tags": ["security"],
    },
    "数据平台": {
        "aliases": ["数据平台", "数据管道", "ETL", "Spark", "离线任务"],
        "intent_tags": ["data"],
    },
    "移动端": {
        "aliases": ["移动端", "App", "崩溃率", "热修复", "推送服务"],
        "intent_tags": ["mobile"],
    },
    "AI & 算法": {
        "aliases": ["AI", "算法", "机器学习", "模型", "推荐质量下降", "模型推理", "GPU"],
        "intent_tags": ["ai", "model"],
    },
    "QA": {
        "aliases": ["QA", "测试", "测试环境", "自动化测试", "发版"],
        "intent_tags": ["qa"],
    },
    "网络 & CDN": {
        "aliases": ["网络", "CDN", "DNS", "DDoS"],
        "intent_tags": ["network", "cdn", "security"],
    },
}


BROAD_QUERY_TERMS = [
    "p0",
    "p1",
    "流程",
    "响应",
    "联动",
    "升级",
    "协同",
    "应急",
    "总体",
    "全局",
]


@dataclass
class MetadataRecord:
    file: str
    document_id: str
    department: str
    key_topics: List[str]
    title: str = ""
    aliases: List[str] = field(default_factory=list)
    intent_tags: List[str] = field(default_factory=list)


@dataclass
class Document:
    id: str
    filename: str
    title: str
    html: str
    plain_text: str
    department: str
    key_topics: List[str]
    aliases: List[str]
    intent_tags: List[str]


@dataclass
class Chunk:
    doc_id: str
    filename: str
    chunk_id: str
    index: int
    section: str
    department: str
    key_topics: List[str]
    intent_tags: List[str]
    text: str
    previous_chunk_id: str | None = None
    next_chunk_id: str | None = None


@dataclass
class ChunkMatch:
    chunk: Chunk
    score: float


@dataclass
class ProceduralFallbackContext:
    shared_steps: Dict[str, List[str]]
    branch_steps: Dict[str, List[str]]


@dataclass
class ToolTraceEvent:
    type: str
    tool: str
    input: str
    output_preview: str = ""


@dataclass
class ChatTurn:
    role: str
    content: str
    tool_trace: List[ToolTraceEvent] = field(default_factory=list)


@dataclass
class ChatResponse:
    session_id: str
    answer: str
    tool_trace: List[ToolTraceEvent]
    sources: List[dict]
    used_model: str
    mode: str


@dataclass
class ChatSessionSummary:
    session_id: str
    title: str
    preview: str
    turn_count: int


@dataclass
class ChatSessionDetail:
    session_id: str
    history: List[ChatTurn]
    latest_tool_trace: List[ToolTraceEvent]


@dataclass
class RouteCandidate:
    metadata: MetadataRecord
    score: float


@dataclass
class FileSelectionResult:
    files: List[str]
    reason: str = ""


@dataclass
class RouteSelection:
    records: List[MetadataRecord]
    filenames: List[str]
    mode: str
    reason: str = ""


StreamEventCallback = Callable[[dict], None]


DIAGNOSTIC_ENV_VAR = "PHASE3_DIAGNOSTICS"
DIAGNOSTIC_TRUNCATE_LIMIT = 240
DIAGNOSTIC_LOGGER = logging.getLogger("phase3.diagnostics")
if not DIAGNOSTIC_LOGGER.handlers:
    _diagnostic_handler = logging.StreamHandler()
    _diagnostic_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    DIAGNOSTIC_LOGGER.addHandler(_diagnostic_handler)
DIAGNOSTIC_LOGGER.setLevel(logging.INFO)
DIAGNOSTIC_LOGGER.propagate = False


def diagnostics_enabled() -> bool:
    return os.environ.get(DIAGNOSTIC_ENV_VAR, "").strip().lower() in {"1", "true", "yes", "on"}


def truncate_for_diagnostics(text: str, limit: int = DIAGNOSTIC_TRUNCATE_LIMIT) -> str:
    normalized = normalize_whitespace(text)
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3] + "..."


def exception_diagnostic_payload(exc: Exception) -> Dict[str, str]:
    return {
        "exceptionType": type(exc).__name__,
        "exceptionMessage": str(exc),
    }


def log_diagnostic(event: str, **payload: object) -> None:
    if not diagnostics_enabled():
        return

    normalized_payload: Dict[str, object] = {"event": event}
    for key, value in payload.items():
        if value is None:
            continue
        if isinstance(value, Path):
            normalized_payload[key] = str(value)
            continue
        if isinstance(value, str):
            normalized_payload[key] = truncate_for_diagnostics(value, limit=600)
            continue
        if isinstance(value, list):
            normalized_payload[key] = [
                truncate_for_diagnostics(item, limit=120) if isinstance(item, str) else item
                for item in value
            ]
            continue
        normalized_payload[key] = value

    DIAGNOSTIC_LOGGER.info(
        "%s",
        json.dumps(normalized_payload, ensure_ascii=False, default=str),
    )


class FileSelector(Protocol):
    @property
    def enabled(self) -> bool:
        ...

    def select_files(self, question: str, metadata_text: str) -> FileSelectionResult:
        ...


class VisibleTextHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._text_parts: List[str] = []
        self._title_parts: List[str] = []
        self._skip_depth = 0
        self._capture_title = False

    def handle_starttag(self, tag: str, attrs) -> None:  # type: ignore[override]
        tag = tag.lower()
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        elif tag == "title":
            self._capture_title = True
        elif tag in {
            "p",
            "div",
            "br",
            "li",
            "section",
            "article",
            "header",
            "footer",
            "main",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
        }:
            self._text_parts.append(" ")

    def handle_endtag(self, tag: str) -> None:  # type: ignore[override]
        tag = tag.lower()
        if tag in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._capture_title = False
        elif tag in {
            "p",
            "div",
            "li",
            "section",
            "article",
            "header",
            "footer",
            "main",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
        }:
            self._text_parts.append(" ")

    def handle_data(self, data: str) -> None:  # type: ignore[override]
        if self._skip_depth > 0:
            return
        text = unescape(data)
        if self._capture_title:
            self._title_parts.append(text)
        self._text_parts.append(text)

    def handle_entityref(self, name: str) -> None:  # type: ignore[override]
        self.handle_data(unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:  # type: ignore[override]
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
            for index in range(len(run) - 1):
                tokens.append(run[index : index + 2])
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


def detect_query_intents(query: str) -> List[str]:
    normalized = normalize_text(query)
    intents: List[str] = []
    if any(term in normalized for term in ["oom", "超时", "后端", "服务"]):
        intents.extend(["backend", "service", "oom"])
    if any(term in normalized for term in ["数据库", "主从", "慢查询", "连接池", "复制"]):
        intents.append("database")
    if any(term in normalized for term in ["前端", "白屏", "兼容", "浏览器"]):
        intents.append("frontend")
    if any(term in normalized for term in ["安全", "黑客", "入侵", "漏洞", "ddos"]):
        intents.append("security")
    if any(term in normalized for term in ["sre", "监控", "告警", "容量", "p0", "war room", "响应"]):
        intents.extend(["sre", "incident"])
    if any(term in normalized for term in ["模型", "机器学习", "推荐", "推理", "gpu", "ai"]):
        intents.extend(["ai", "model"])
    if any(term in normalized for term in ["网络", "cdn", "dns"]):
        intents.extend(["network", "cdn"])
    if any(term in normalized for term in ["测试", "qa", "发版"]):
        intents.append("qa")
    if any(term in normalized for term in ["etl", "spark", "数据管道", "数据平台"]):
        intents.append("data")
    if any(term in normalized for term in ["app", "移动端", "热修复", "推送"]):
        intents.append("mobile")

    ordered: List[str] = []
    seen: set[str] = set()
    for intent in intents:
        if intent not in seen:
            seen.add(intent)
            ordered.append(intent)
    return ordered


def is_broad_question(query: str, intents: Sequence[str] | None = None) -> bool:
    normalized = normalize_text(query)
    query_intents = list(intents or detect_query_intents(query))
    intent_groups = set()
    for intent in query_intents:
        if intent in {"backend", "service", "oom"}:
            intent_groups.add("backend")
        elif intent in {"sre", "infra", "incident"}:
            intent_groups.add("sre")
        elif intent in {"ai", "model"}:
            intent_groups.add("ai")
        else:
            intent_groups.add(intent)
    return any(term in normalized for term in BROAD_QUERY_TERMS) or len(intent_groups) >= 2


def score_overlap(query_terms: Sequence[str], text_terms: Sequence[str]) -> float:
    if not query_terms or not text_terms:
        return 0.0
    text_set = set(text_terms)
    matches = 0.0
    for term in query_terms:
        if term in text_set:
            matches += 1.0
        elif len(term) > 2 and any(term in candidate or candidate in term for candidate in text_set):
            matches += 0.5
    return matches


def parse_metadata_records(raw: list | dict) -> Dict[str, MetadataRecord]:
    if not isinstance(raw, list):
        raise ValueError("Metadata file must be a list of document records.")

    metadata_by_id: Dict[str, MetadataRecord] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError(f"Invalid metadata record: {item}")
        doc_id = str(item.get("document_id", "")).strip()
        filename = str(item.get("file", f"{doc_id}.html")).strip()
        department = str(item.get("department", "")).strip()
        raw_topics = item.get("key_topics")
        if not doc_id or not filename or not department or not isinstance(raw_topics, list):
            raise ValueError(f"Invalid metadata record: {item}")
        title = str(item.get("title", "")).strip()
        raw_aliases = item.get("aliases")
        aliases = [str(alias).strip() for alias in raw_aliases if str(alias).strip()] if isinstance(raw_aliases, list) else []
        raw_intent_tags = item.get("intent_tags")
        intent_tags = (
            [str(tag).strip() for tag in raw_intent_tags if str(tag).strip()]
            if isinstance(raw_intent_tags, list)
            else []
        )
        profile = get_department_profile(department)
        aliases = dedupe_preserve_order(list(profile["aliases"]) + aliases)
        intent_tags = dedupe_preserve_order(list(profile["intent_tags"]) + intent_tags)
        metadata_by_id[doc_id] = MetadataRecord(
            file=filename,
            document_id=doc_id,
            department=department,
            key_topics=[str(topic) for topic in raw_topics],
            title=title,
            aliases=aliases,
            intent_tags=intent_tags,
        )
    return metadata_by_id


def metadata_records_to_text(metadata_records: Dict[str, MetadataRecord]) -> str:
    items = [
        {
            "file": record.file,
            "document_id": record.document_id,
            "department": record.department,
            "key_topics": list(record.key_topics),
            "title": record.title,
            "aliases": list(record.aliases),
            "intent_tags": list(record.intent_tags),
        }
        for record in sorted(metadata_records.values(), key=lambda item: item.document_id)
    ]
    return json.dumps(items, ensure_ascii=False, indent=2)


def load_metadata_from_text(text: str) -> Dict[str, MetadataRecord]:
    return parse_metadata_records(json.loads(text))


def read_json_file(path: Path) -> list | dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_metadata(metadata_path: Path = DEFAULT_METADATA_PATH) -> Dict[str, MetadataRecord]:
    return parse_metadata_records(read_json_file(metadata_path))


def slugify_document_id(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", normalize_text(value))
    slug = slug.strip("-")
    return slug or "document"


def dedupe_preserve_order(values: Sequence[str]) -> List[str]:
    ordered: List[str] = []
    seen: set[str] = set()
    for value in values:
        item = normalize_whitespace(str(value))
        if not item:
            continue
        marker = normalize_text(item)
        if marker in seen:
            continue
        seen.add(marker)
        ordered.append(item)
    return ordered


def get_department_profile(department: str) -> dict[str, List[str]]:
    if department in DEPARTMENT_PROFILES:
        return DEPARTMENT_PROFILES[department]

    normalized = normalize_text(department).replace(" ", "")
    for candidate, profile in DEPARTMENT_PROFILES.items():
        if normalize_text(candidate).replace(" ", "") == normalized:
            return profile
    return {"aliases": [], "intent_tags": []}


def extract_title_topics(title: str) -> List[str]:
    cleaned_title = normalize_whitespace(re.sub(r"\bOn-Call SOP\b", "", title, flags=re.IGNORECASE))
    return dedupe_preserve_order(
        [
            part.strip(" -:：|")
            for part in re.split(r"[|/&]|和|与", cleaned_title)
            if part.strip(" -:：|")
        ]
    )


def infer_department(text: str, title: str, filename: str) -> str:
    normalized_title = normalize_text(title)
    normalized_text = normalize_text(text)
    normalized_filename = normalize_text(filename)
    department_keywords = [
        ("安全团队", ["安全", "入侵", "漏洞", "waf", "ids", "ddos", "泄露"]),
        ("网络 & CDN", ["网络", "cdn", "dns", "负载均衡", "vpc", "专线", "机房"]),
        ("SRE", ["sre", "kubernetes", "k8s", "infra", "terraform", "ansible", "war room", "基础设施", "ci/cd"]),
        ("数据库DBA", ["数据库", "dba", "mysql", "postgresql", "redis", "mongo", "复制", "主从"]),
        ("前端", ["前端", "web", "浏览器", "白屏", "静态资源", "首屏", "h5", "webview"]),
        ("移动端", ["移动", "android", "ios", "flutter", "app", "anr", "崩溃率"]),
        ("AI & 算法", ["ai", "算法", "模型", "推理", "推荐", "gpu", "nlp", "cv", "搜索排序"]),
        ("数据平台", ["数据平台", "etl", "spark", "flink", "hadoop", "kafka", "hive", "仓库"]),
        ("QA", ["qa", "测试", "自动化", "回归", "发布", "质量保障"]),
        ("后端服务", ["后端", "服务", "oom", "超时", "熔断", "降级", "接口"]),
    ]
    scored_departments: List[tuple[int, str]] = []
    for department, keywords in department_keywords:
        score = 0
        for keyword in keywords:
            if keyword in normalized_title:
                score += 4
            if keyword in normalized_filename:
                score += 2
            if keyword in normalized_text:
                score += 1
        scored_departments.append((score, department))

    scored_departments.sort(key=lambda item: (-item[0], item[1]))
    if scored_departments and scored_departments[0][0] >= 3:
        return scored_departments[0][1]
    title_topics = extract_title_topics(title)
    if title_topics:
        return title_topics[0]
    return Path(filename).stem


def infer_intent_tags(text: str, title: str, department: str) -> List[str]:
    profile = get_department_profile(department)
    normalized = normalize_text(f"{title} {department}")
    tag_keywords = [
        ("incident", ["p0", "p1", "故障响应", "应急", "升级", "war room"]),
        ("security", ["安全", "入侵", "漏洞", "ddos", "泄露"]),
        ("network", ["网络", "dns", "vpc", "负载均衡"]),
        ("cdn", ["cdn"]),
        ("database", ["数据库", "dba", "mysql", "postgresql", "redis", "mongo", "主从", "复制"]),
        ("oom", ["oom", "内存"]),
        ("service", ["服务", "接口", "可用性"]),
        ("infra", ["kubernetes", "k8s", "terraform", "ansible", "集群", "基础设施"]),
        ("ai", ["ai", "算法", "推荐", "nlp", "cv"]),
        ("model", ["模型", "推理", "gpu"]),
        ("mobile", ["移动", "android", "ios", "app", "flutter"]),
        ("frontend", ["前端", "web", "白屏", "浏览器"]),
        ("data", ["数据平台", "etl", "spark", "flink", "kafka", "hadoop", "hive"]),
        ("qa", ["qa", "测试", "回归", "质量"]),
    ]
    inferred = list(profile["intent_tags"])
    for tag, keywords in tag_keywords:
        if any(keyword in normalized for keyword in keywords):
            inferred.append(tag)
    return dedupe_preserve_order(inferred)


def infer_aliases(text: str, title: str, department: str, key_topics: Sequence[str], intent_tags: Sequence[str]) -> List[str]:
    profile = get_department_profile(department)
    candidates = [
        title,
        department,
        Path(title).stem,
        *profile["aliases"],
        *key_topics[:6],
    ]
    return dedupe_preserve_order(candidates)


def infer_key_topics(text: str, title: str, department: str) -> List[str]:
    candidates: List[str] = []
    candidates.extend(extract_title_topics(title))
    candidates.extend(re.findall(r"场景[一二三四五六七八九十0-9]+[:：]\s*([^\s。；]{2,32})", text))
    candidates.extend(re.findall(r"(?:步骤|分支|指标|告警)[:：]\s*([^\s。；]{2,24})", text))
    if department.strip():
        candidates.insert(0, department.strip())

    topics = dedupe_preserve_order(candidates)
    return topics[:6] or [department or title or "On-Call SOP"]


def build_metadata_record_from_html_file(path: Path, existing_record: MetadataRecord | None = None) -> MetadataRecord:
    html = path.read_text(encoding="utf-8", errors="ignore")
    parser = VisibleTextHTMLParser()
    parser.feed(html)
    title = parser.title or path.stem
    text = parser.text
    department = infer_department(text, title, path.name)
    key_topics = infer_key_topics(text, title, department)
    intent_tags = infer_intent_tags(text, title, department)
    aliases = infer_aliases(text, title, department, key_topics, intent_tags)
    document_id = existing_record.document_id if existing_record is not None else slugify_document_id(path.stem)
    return MetadataRecord(
        file=path.name,
        document_id=document_id,
        department=department,
        key_topics=key_topics,
        title=title,
        aliases=aliases,
        intent_tags=intent_tags,
    )


def synchronize_metadata_index(
    data_dir: Path = DEFAULT_DATA_DIR,
    metadata_path: Path = DEFAULT_METADATA_PATH,
) -> Dict[str, MetadataRecord]:
    html_paths = sorted(path for path in data_dir.glob("*.html") if path.is_file())
    existing_by_file: Dict[str, MetadataRecord] = {}
    if metadata_path.exists():
        for record in load_metadata(metadata_path).values():
            existing_by_file[record.file] = record

    synchronized: Dict[str, MetadataRecord] = {}
    for html_path in html_paths:
        existing_record = existing_by_file.get(html_path.name)
        record = build_metadata_record_from_html_file(html_path, existing_record)
        synchronized[record.document_id] = record

    metadata_path.write_text(metadata_records_to_text(synchronized), encoding="utf-8")
    return synchronized


def parse_document(doc_id: str, html: str, metadata: MetadataRecord) -> Document:
    parser = VisibleTextHTMLParser()
    parser.feed(html)
    title = parser.title or doc_id
    return Document(
        id=doc_id,
        filename=metadata.file,
        title=title,
        html=html,
        plain_text=parser.text,
        department=metadata.department,
        key_topics=list(metadata.key_topics),
        aliases=list(metadata.aliases),
        intent_tags=list(metadata.intent_tags),
    )


def load_documents(
    data_dir: Path = DEFAULT_DATA_DIR,
    metadata_path: Path = DEFAULT_METADATA_PATH,
) -> Dict[str, Document]:
    metadata_by_id = load_metadata(metadata_path)
    documents: Dict[str, Document] = {}
    for doc_id, metadata in metadata_by_id.items():
        html_path = data_dir / metadata.file
        if not html_path.exists():
            raise FileNotFoundError(f"Missing SOP file: {html_path}")
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        documents[doc_id] = parse_document(doc_id, html, metadata)
    return documents


def split_into_chunks(
    document: Document,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> List[Chunk]:
    text = normalize_whitespace(document.plain_text)
    if not text:
        return []

    segments = [
        segment.strip()
        for segment in re.split(
            r"(?= [一二三四五六七八九十]+、)|(?= 场景[一二三四五六七八九十])|(?= [0-9]+\.)",
            f" {text}",
        )
        if segment.strip()
    ]
    if not segments:
        segments = [text]

    chunks: List[Chunk] = []
    chunk_index = 0
    for segment in segments:
        start = 0
        while start < len(segment):
            end = min(len(segment), start + chunk_size)
            chunk_text = normalize_whitespace(segment[start:end])
            if not chunk_text:
                break
            chunk_id = f"{document.id}-chunk-{chunk_index:03d}"
            section = segment[:32]
            chunks.append(
                Chunk(
                    doc_id=document.id,
                    filename=document.filename,
                    chunk_id=chunk_id,
                    index=chunk_index,
                    section=section,
                    department=document.department,
                    key_topics=list(document.key_topics),
                    intent_tags=list(document.intent_tags),
                    text=chunk_text,
                )
            )
            chunk_index += 1
            if end >= len(segment):
                break
            start = max(end - overlap, start + 1)

    for index, chunk in enumerate(chunks):
        if index > 0:
            chunk.previous_chunk_id = chunks[index - 1].chunk_id
        if index + 1 < len(chunks):
            chunk.next_chunk_id = chunks[index + 1].chunk_id
    return chunks


class FileTool:
    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR) -> None:
        self.data_dir = data_dir.resolve()

    def validate_filename(self, fname: str) -> Path:
        candidate = (fname or "").strip()
        if not candidate:
            raise ValueError("Filename is required.")
        if any(token in candidate for token in ["*", "?", "[", "]"]):
            raise ValueError("Wildcard patterns are not allowed.")
        if "\\" in candidate or "/" in candidate:
            raise ValueError("Only a single filename is allowed.")
        if candidate in {".", ".."}:
            raise ValueError("Directory reads are not allowed.")
        resolved = (self.data_dir / candidate).resolve()
        if resolved.parent != self.data_dir:
            raise ValueError("Path traversal is not allowed.")
        if not resolved.is_file():
            raise FileNotFoundError(f"File not found: {candidate}")
        return resolved

    def read_file(self, fname: str) -> str:
        path = self.validate_filename(fname)
        return path.read_text(encoding="utf-8", errors="ignore")


def create_openai_client(timeout: float = DEFAULT_OPENAI_TIMEOUT_SECONDS):
    disabled = os.environ.get("PHASE3_FORCE_FALLBACK", "").strip().lower() in {"1", "true", "yes"}
    api_key_present = bool(os.environ.get("OPENAI_API_KEY"))
    if OpenAI is None or not api_key_present or disabled:
        reasons: List[str] = []
        if OpenAI is None:
            reasons.append("openai_sdk_missing")
        if not api_key_present:
            reasons.append("missing_openai_api_key")
        if disabled:
            reasons.append("forced_fallback_env")
        log_diagnostic(
            "openai_client.unavailable",
            timeoutSeconds=timeout,
            openaiImported=OpenAI is not None,
            apiKeyPresent=api_key_present,
            forceFallback=disabled,
            reason=",".join(reasons),
        )
        return None
    log_diagnostic(
        "openai_client.ready",
        timeoutSeconds=timeout,
        openaiImported=True,
        apiKeyPresent=api_key_present,
        forceFallback=disabled,
    )
    return OpenAI(timeout=timeout)


class OpenAIFileSelector:
    def __init__(self, model_name: str = DEFAULT_MODEL_NAME) -> None:
        self.model_name = model_name
        self.timeout_seconds = DEFAULT_OPENAI_TIMEOUT_SECONDS
        self.client = create_openai_client()

    @property
    def enabled(self) -> bool:
        return self.client is not None

    @staticmethod
    def parse_selection_output(output_text: str) -> FileSelectionResult:
        candidates: List[str] = []
        stripped = output_text.strip()
        if stripped:
            candidates.append(stripped)

        fence_matches = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, flags=re.DOTALL)
        candidates.extend(fence_matches)

        first_brace = stripped.find("{")
        last_brace = stripped.rfind("}")
        if first_brace >= 0 and last_brace > first_brace:
            candidates.append(stripped[first_brace : last_brace + 1])

        for candidate in candidates:
            try:
                payload = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if not isinstance(payload, dict):
                continue
            raw_files = payload.get("files")
            reason = str(payload.get("reason", "")).strip()
            if isinstance(raw_files, list):
                files = [str(item).strip() for item in raw_files if str(item).strip()]
                return FileSelectionResult(files=files, reason=reason)

        raise ValueError("Router output is not valid JSON with a files array.")

    def select_files(self, question: str, metadata_text: str) -> FileSelectionResult:
        if not self.enabled:
            raise RuntimeError("OpenAI router is not configured.")

        start_time = time.perf_counter()
        prompt = (
            "User question:\n"
            f"{question}\n\n"
            "Metadata JSON:\n"
            f"{metadata_text}\n\n"
            "Choose which filenames should be read next.\n"
            "Rules:\n"
            "- Choose only filenames that appear in the metadata JSON.\n"
            "- Choose 1 file if that is enough, or more if needed.\n"
            f"- Never choose more than {MAX_ROUTE_FILES} files.\n"
            "- Do not answer the question.\n"
            "- Do not return directories, wildcards, or invented filenames.\n"
            'Return JSON only in this format: {"files":["..."],"reason":"..."}\n'
        )
        log_diagnostic(
            "router.start",
            model=self.model_name,
            timeoutSeconds=self.timeout_seconds,
            question=question,
            metadataBytes=len(metadata_text.encode("utf-8")),
        )
        response_text = ""
        try:
            response = self.client.responses.create(
                model=self.model_name,
                input=[
                    {"role": "system", "content": DEFAULT_ROUTER_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                reasoning={"effort": "low"},
                text={"verbosity": "low"},
            )
            response_text = response.output_text
            selection = self.parse_selection_output(response_text)
            log_diagnostic(
                "router.success",
                model=self.model_name,
                timeoutSeconds=self.timeout_seconds,
                elapsedMs=round((time.perf_counter() - start_time) * 1000, 2),
                selectedFiles=selection.files,
                reason=selection.reason,
            )
            return selection
        except Exception as exc:
            log_diagnostic(
                "router.failure",
                model=self.model_name,
                timeoutSeconds=self.timeout_seconds,
                elapsedMs=round((time.perf_counter() - start_time) * 1000, 2),
                question=question,
                responsePreview=response_text,
                **exception_diagnostic_payload(exc),
            )
            raise


class OpenAIAnswerSynthesizer:
    def __init__(self, model_name: str = DEFAULT_MODEL_NAME) -> None:
        self.model_name = model_name
        self.timeout_seconds = DEFAULT_OPENAI_TIMEOUT_SECONDS
        self.client = create_openai_client()

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def synthesize(
        self,
        question: str,
        evidence_blocks: Sequence[str],
        history: Sequence[ChatTurn],
        source_filenames: Sequence[str],
    ) -> tuple[str, str]:
        if not self.enabled:
            raise RuntimeError("OpenAI client is not configured.")

        start_time = time.perf_counter()
        history_text = "\n".join(f"{turn.role}: {turn.content}" for turn in history[-6:])
        evidence_text = "\n\n".join(evidence_blocks)
        prompt = (
            f"Question:\n{question}\n\n"
            f"Conversation history:\n{history_text or '(none)'}\n\n"
            f"Sources:\n{', '.join(source_filenames)}\n\n"
            f"Evidence:\n{evidence_text}\n\n"
            "Respond in Chinese with clear operational steps. Use this structure when relevant:\n"
            "1. 问题理解\n2. 立即处置\n3. 排查步骤\n4. 升级/联动\n5. 恢复与验证\n6. 后续跟进\n"
        )
        log_diagnostic(
            "synthesizer.single.start",
            model=self.model_name,
            timeoutSeconds=self.timeout_seconds,
            question=question,
            sourceFiles=list(source_filenames),
            evidenceBlockCount=len(evidence_blocks),
        )
        try:
            response = self.client.responses.create(
                model=self.model_name,
                input=[
                    {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                reasoning={"effort": "medium"},
                text={"verbosity": "medium"},
            )
            answer_text = response.output_text.strip()
            log_diagnostic(
                "synthesizer.single.success",
                model=self.model_name,
                timeoutSeconds=self.timeout_seconds,
                elapsedMs=round((time.perf_counter() - start_time) * 1000, 2),
                sourceFiles=list(source_filenames),
                answerPreview=answer_text,
            )
            return answer_text, self.model_name
        except Exception as exc:
            log_diagnostic(
                "synthesizer.single.failure",
                model=self.model_name,
                timeoutSeconds=self.timeout_seconds,
                elapsedMs=round((time.perf_counter() - start_time) * 1000, 2),
                question=question,
                sourceFiles=list(source_filenames),
                evidenceBlockCount=len(evidence_blocks),
                **exception_diagnostic_payload(exc),
            )
            raise


class OpenAIMultiFileMixtureSynthesizer:
    def __init__(self, model_name: str = DEFAULT_MODEL_NAME) -> None:
        self.model_name = model_name
        self.timeout_seconds = DEFAULT_MULTI_FILE_OPENAI_TIMEOUT_SECONDS
        self.client = create_openai_client(timeout=DEFAULT_MULTI_FILE_OPENAI_TIMEOUT_SECONDS)

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def synthesize(
        self,
        question: str,
        evidence_blocks: Sequence[str],
        history: Sequence[ChatTurn],
        source_filenames: Sequence[str],
    ) -> tuple[str, str]:
        if not self.enabled:
            raise RuntimeError("OpenAI client is not configured.")

        start_time = time.perf_counter()
        history_text = "\n".join(f"{turn.role}: {turn.content}" for turn in history[-6:])
        evidence_text = "\n\n".join(evidence_blocks)
        prompt = (
            f"Question:\n{question}\n\n"
            f"Conversation history:\n{history_text or '(none)'}\n\n"
            f"Selected source files:\n{', '.join(source_filenames)}\n\n"
            f"Extracted grounded evidence:\n{evidence_text}\n\n"
            "Task:\n"
            "- Combine the evidence into one coherent Chinese incident-handling procedure.\n"
            "- Use only the provided evidence.\n"
            "- Analyze how the files complement each other before writing the answer.\n"
            "- Do not answer file by file.\n"
            "- Deduplicate overlapping ideas across files.\n"
            "- Merge complementary steps into one ordered workflow with clear transitions.\n"
            "- If files cover different parts of the incident, integrate them into one actionable procedure.\n"
            "- Return a practical step-by-step workflow the user can actually follow.\n"
            "- Keep the answer grounded and do not invent unsupported procedures.\n\n"
            "Output structure:\n"
            "1. 问题理解\n2. 立即处置\n3. 排查步骤\n4. 升级/联动\n5. 恢复与验证\n6. 后续跟进\n"
        )
        log_diagnostic(
            "synthesizer.multi.start",
            model=self.model_name,
            timeoutSeconds=self.timeout_seconds,
            question=question,
            sourceFiles=list(source_filenames),
            evidenceBlockCount=len(evidence_blocks),
        )
        try:
            response = self.client.responses.create(
                model=self.model_name,
                input=[
                    {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                reasoning={"effort": "medium"},
                text={"verbosity": "medium"},
            )
            answer_text = response.output_text.strip()
            log_diagnostic(
                "synthesizer.multi.success",
                model=self.model_name,
                timeoutSeconds=self.timeout_seconds,
                elapsedMs=round((time.perf_counter() - start_time) * 1000, 2),
                sourceFiles=list(source_filenames),
                answerPreview=answer_text,
            )
            return answer_text, self.model_name
        except Exception as exc:
            log_diagnostic(
                "synthesizer.multi.failure",
                model=self.model_name,
                timeoutSeconds=self.timeout_seconds,
                elapsedMs=round((time.perf_counter() - start_time) * 1000, 2),
                question=question,
                sourceFiles=list(source_filenames),
                evidenceBlockCount=len(evidence_blocks),
                **exception_diagnostic_payload(exc),
            )
            raise


class GroundedFallbackSynthesizer:
    def synthesize(
        self,
        question: str,
        evidence_blocks: Sequence[str],
        history: Sequence[ChatTurn],
        source_filenames: Sequence[str],
    ) -> tuple[str, str]:
        bullet_steps: List[str] = []
        for block in evidence_blocks[:3]:
            sentences = [
                segment.strip()
                for segment in re.split(r"[。；;!?！？\n]+", block)
                if segment.strip()
            ]
            for sentence in sentences[:4]:
                if sentence not in bullet_steps:
                    bullet_steps.append(sentence)

        if not bullet_steps:
            bullet_steps.append("未从已读取的 SOP 片段中提取到明确步骤，请补充更具体的问题。")

        answer_lines = [
            f"问题理解：针对“{question}”，系统结合 {', '.join(source_filenames)} 中的已读取证据生成以下处置建议。",
            "立即处置：先确认影响范围、告警状态和最近变更，优先执行能够止损的动作。",
            "排查步骤：",
        ]
        for index, step in enumerate(bullet_steps[:6], start=1):
            answer_lines.append(f"{index}. {step}")
        answer_lines.append("升级/联动：如果短时间内无法恢复，请按照对应 SOP 的升级路径联系相关团队。")
        answer_lines.append("恢复与验证：处置后持续观察监控、错误率和关键业务指标是否恢复。")
        answer_lines.append("后续跟进：记录根因、处理动作和待补充的防御或修复项。")
        return "\n".join(answer_lines), "grounded-fallback"


class PhaseThreeAgent:
    def __init__(
        self,
        data_dir: Path = DEFAULT_DATA_DIR,
        metadata_path: Path = DEFAULT_METADATA_PATH,
        model_name: str = DEFAULT_MODEL_NAME,
        file_selector: FileSelector | None = None,
    ) -> None:
        self.data_dir = data_dir.resolve()
        self.metadata_path = metadata_path.resolve()
        synchronize_metadata_index(self.data_dir, self.metadata_path)
        self.metadata_filename = metadata_path.name
        self.file_tool = FileTool(self.data_dir)
        self.sessions: Dict[str, List[ChatTurn]] = {}
        self.model_name = model_name
        self.file_selector = file_selector or OpenAIFileSelector(model_name=model_name)
        self.ai_synthesizer = OpenAIAnswerSynthesizer(model_name=model_name)
        self.multi_file_synthesizer = OpenAIMultiFileMixtureSynthesizer(model_name=model_name)
        self.fallback_synthesizer = GroundedFallbackSynthesizer()

    def _emit_stream_event(
        self,
        event_callback: StreamEventCallback | None,
        event_type: str,
        **payload,
    ) -> None:
        if event_callback is None:
            return
        event_callback({"type": event_type, **payload})

    def _emit_tool_trace_event(
        self,
        event_callback: StreamEventCallback | None,
        event: ToolTraceEvent,
    ) -> None:
        self._emit_stream_event(
            event_callback,
            event.type,
            tool=event.tool,
            input=event.input,
            outputPreview=event.output_preview,
        )

    def _stream_answer_deltas(
        self,
        answer: str,
        event_callback: StreamEventCallback | None,
        chunk_size: int = 48,
    ) -> None:
        if event_callback is None or not answer:
            return
        for start in range(0, len(answer), chunk_size):
            self._emit_stream_event(
                event_callback,
                "assistant_delta",
                delta=answer[start : start + chunk_size],
            )

    def get_session_history(self, session_id: str) -> List[ChatTurn]:
        return list(self.sessions.get(session_id, []))

    def get_session_detail(self, session_id: str) -> ChatSessionDetail | None:
        history = self.sessions.get(session_id)
        if history is None:
            return None

        latest_tool_trace: List[ToolTraceEvent] = []
        for turn in reversed(history):
            if turn.role == "assistant" and turn.tool_trace:
                latest_tool_trace = list(turn.tool_trace)
                break

        return ChatSessionDetail(
            session_id=session_id,
            history=list(history),
            latest_tool_trace=latest_tool_trace,
        )

    def list_session_summaries(self) -> List[ChatSessionSummary]:
        summaries: List[ChatSessionSummary] = []
        for session_id, history in self.sessions.items():
            user_turn = next((turn for turn in history if turn.role == "user"), None)
            assistant_turn = next((turn for turn in reversed(history) if turn.role == "assistant"), None)
            title = normalize_whitespace((user_turn.content if user_turn else session_id)[:48]) or session_id
            preview_source = assistant_turn.content if assistant_turn else (user_turn.content if user_turn else "")
            preview = normalize_whitespace(preview_source[:96])
            summaries.append(
                ChatSessionSummary(
                    session_id=session_id,
                    title=title,
                    preview=preview,
                    turn_count=len(history),
                )
            )

        summaries.sort(key=lambda item: item.session_id, reverse=True)
        return summaries

    def _routing_terms_for_record(self, record: MetadataRecord) -> List[str]:
        routing_terms: List[str] = []
        routing_terms.extend(record.key_topics)
        routing_terms.extend(record.aliases)
        routing_terms.extend(record.intent_tags)
        routing_terms.append(record.department)
        if record.title:
            routing_terms.append(record.title)
        routing_terms.append(record.document_id)
        routing_terms.append(record.file)
        return routing_terms

    def _score_metadata_route(
        self,
        question: str,
        record: MetadataRecord,
        query_terms: Sequence[str],
        query_intents: Sequence[str],
        broad_question: bool,
    ) -> float:
        routing_terms = tokenize(" ".join(self._routing_terms_for_record(record)))
        score = 1.4 * score_overlap(query_terms, routing_terms)
        score += 0.9 * len(set(query_intents).intersection(record.intent_tags))
        if broad_question:
            broad_terms = tokenize(
                " ".join(record.key_topics + record.intent_tags + [record.department, record.title])
            )
            score += 0.35 * score_overlap(query_terms, broad_terms)
            if "incident" in record.intent_tags or "sre" in record.intent_tags:
                score += 0.15
        return score

    def route_documents_fallback(
        self,
        question: str,
        metadata_records: Dict[str, MetadataRecord] | None = None,
    ) -> List[MetadataRecord]:
        metadata = metadata_records or load_metadata(self.metadata_path)
        query_terms = tokenize(question)
        query_intents = detect_query_intents(question)
        broad_question = is_broad_question(question, query_intents)
        ranked = [
            RouteCandidate(
                metadata=record,
                score=self._score_metadata_route(
                    question,
                    record,
                    query_terms,
                    query_intents,
                    broad_question,
                ),
            )
            for record in metadata.values()
        ]
        ranked.sort(key=lambda item: (-item.score, item.metadata.document_id))
        if not ranked:
            return []

        if not broad_question:
            return [ranked[0].metadata]

        positive = [item.metadata for item in ranked if item.score > 0]
        if len(positive) >= 2:
            return positive[:MAX_ROUTE_FILES]

        fallback = [item.metadata for item in ranked[: min(MAX_ROUTE_FILES, len(ranked))]]
        if len(fallback) == 1 and len(ranked) > 1:
            fallback.append(ranked[1].metadata)
        return fallback[:MAX_ROUTE_FILES]

    def validate_selected_filenames(
        self,
        filenames: Sequence[str],
        metadata_records: Dict[str, MetadataRecord],
    ) -> List[str]:
        allowed = {record.file for record in metadata_records.values()}
        validated: List[str] = []
        seen: set[str] = set()
        for filename in filenames:
            candidate = str(filename).strip()
            if not candidate or candidate in seen:
                continue
            if candidate not in allowed:
                raise ValueError(f"Filename is not present in metadata: {candidate}")
            self.file_tool.validate_filename(candidate)
            seen.add(candidate)
            validated.append(candidate)
            if len(validated) >= MAX_ROUTE_FILES:
                break
        if not validated:
            raise ValueError("No valid filenames were selected.")
        return validated

    def build_route_selection(
        self,
        filenames: Sequence[str],
        metadata_records: Dict[str, MetadataRecord],
        mode: str,
        reason: str = "",
    ) -> RouteSelection:
        metadata_by_file = {record.file: record for record in metadata_records.values()}
        records = [metadata_by_file[filename] for filename in filenames if filename in metadata_by_file]
        return RouteSelection(records=records, filenames=list(filenames), mode=mode, reason=reason)

    def expand_broad_question_selection(
        self,
        question: str,
        filenames: Sequence[str],
        metadata_records: Dict[str, MetadataRecord],
    ) -> List[str]:
        validated = self.validate_selected_filenames(filenames, metadata_records)
        if not is_broad_question(question) or len(validated) != 1:
            return validated

        fallback_records = self.route_documents_fallback(question, metadata_records)
        merged = list(validated)
        for record in fallback_records:
            if record.file in merged:
                continue
            merged.append(record.file)
            if len(merged) >= MAX_ROUTE_FILES:
                break
        return self.validate_selected_filenames(merged, metadata_records)

    def select_route(
        self,
        question: str,
        metadata_text: str,
        metadata_records: Dict[str, MetadataRecord],
    ) -> RouteSelection:
        if self.file_selector.enabled:
            try:
                selection = self.file_selector.select_files(question, metadata_text)
                filenames = self.expand_broad_question_selection(question, selection.files, metadata_records)
                route_selection = self.build_route_selection(
                    filenames,
                    metadata_records,
                    mode="llm",
                    reason=selection.reason,
                )
                log_diagnostic(
                    "route.selection.completed",
                    mode=route_selection.mode,
                    reason=route_selection.reason,
                    selectedFiles=route_selection.filenames,
                )
                return route_selection
            except Exception as exc:
                log_diagnostic(
                    "route.selection.fallback",
                    reason="router_exception",
                    question=question,
                    timeoutSeconds=getattr(self.file_selector, "timeout_seconds", None),
                    **exception_diagnostic_payload(exc),
                )
                pass
        else:
            log_diagnostic(
                "route.selection.fallback",
                reason="router_disabled",
                question=question,
                forceFallback=os.environ.get("PHASE3_FORCE_FALLBACK", ""),
                openaiImported=OpenAI is not None,
                apiKeyPresent=bool(os.environ.get("OPENAI_API_KEY")),
            )

        fallback_records = self.route_documents_fallback(question, metadata_records)
        fallback_filenames = self.validate_selected_filenames(
            [record.file for record in fallback_records],
            metadata_records,
        )
        route_selection = self.build_route_selection(fallback_filenames, metadata_records, mode="fallback")
        log_diagnostic(
            "route.selection.completed",
            mode=route_selection.mode,
            reason="route_documents_fallback",
            selectedFiles=route_selection.filenames,
        )
        return route_selection

    def route_documents(
        self,
        question: str,
        metadata_records: Dict[str, MetadataRecord] | None = None,
        metadata_text: str | None = None,
    ) -> List[MetadataRecord]:
        metadata = metadata_records or load_metadata(self.metadata_path)
        routing_metadata_text = metadata_text or metadata_records_to_text(metadata)
        return self.select_route(question, routing_metadata_text, metadata).records

    def score_chunk(self, question: str, chunk: Chunk) -> float:
        query_terms = tokenize(question)
        chunk_terms = tokenize(chunk.text)
        query_intents = detect_query_intents(question)
        score = 1.3 * score_overlap(query_terms, chunk_terms)
        score += 0.7 * score_overlap(
            query_terms,
            tokenize(" ".join(chunk.key_topics + [chunk.department, chunk.section])),
        )
        score += 0.8 * len(set(query_intents).intersection(chunk.intent_tags))
        return score

    def read_with_trace(
        self,
        filename: str,
        trace: List[ToolTraceEvent],
        event_callback: StreamEventCallback | None = None,
    ) -> str:
        tool_call = ToolTraceEvent(type="tool_call", tool="readFile", input=filename)
        trace.append(tool_call)
        self._emit_tool_trace_event(event_callback, tool_call)
        content = self.file_tool.read_file(filename)
        preview = normalize_whitespace(content)[:120]
        tool_result = ToolTraceEvent(
            type="tool_result",
            tool="readFile",
            input=filename,
            output_preview=preview,
        )
        trace.append(tool_result)
        self._emit_tool_trace_event(event_callback, tool_result)
        return content

    def read_metadata_text_with_trace(
        self,
        trace: List[ToolTraceEvent],
        event_callback: StreamEventCallback | None = None,
    ) -> str:
        return self.read_with_trace(self.metadata_filename, trace, event_callback=event_callback)

    def read_metadata_with_trace(
        self,
        trace: List[ToolTraceEvent],
        event_callback: StreamEventCallback | None = None,
    ) -> Dict[str, MetadataRecord]:
        return load_metadata_from_text(
            self.read_metadata_text_with_trace(trace, event_callback=event_callback)
        )

    def _read_candidate_documents(
        self,
        candidates: Sequence[MetadataRecord],
        trace: List[ToolTraceEvent],
        event_callback: StreamEventCallback | None = None,
    ) -> Dict[str, Document]:
        documents: Dict[str, Document] = {}
        for metadata in candidates:
            html = self.read_with_trace(metadata.file, trace, event_callback=event_callback)
            documents[metadata.file] = parse_document(metadata.document_id, html, metadata)
        return documents

    def _score_read_documents(
        self,
        question: str,
        documents: Sequence[Document],
    ) -> tuple[List[ChunkMatch], Dict[str, List[Chunk]], Dict[str, Chunk]]:
        matches: List[ChunkMatch] = []
        chunks_by_file: Dict[str, List[Chunk]] = {}
        chunk_by_id: Dict[str, Chunk] = {}
        for document in documents:
            chunks = split_into_chunks(document)
            chunks_by_file[document.filename] = chunks
            for chunk in chunks:
                chunk_by_id[chunk.chunk_id] = chunk
                matches.append(ChunkMatch(chunk=chunk, score=self.score_chunk(question, chunk)))
        matches.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
        return matches, chunks_by_file, chunk_by_id

    def expand_neighbors(
        self,
        matches: Sequence[ChunkMatch],
        chunk_by_id: Dict[str, Chunk],
    ) -> List[Chunk]:
        selected: List[Chunk] = []
        seen: set[str] = set()
        for match in matches[:TOP_SYNTHESIS_CHUNKS]:
            base_chunk = match.chunk
            neighborhood = [base_chunk]
            previous = base_chunk.previous_chunk_id
            next_chunk = base_chunk.next_chunk_id
            for _ in range(NEIGHBOR_WINDOW):
                if previous and previous in chunk_by_id:
                    neighborhood.append(chunk_by_id[previous])
                    previous = chunk_by_id[previous].previous_chunk_id
                if next_chunk and next_chunk in chunk_by_id:
                    neighborhood.append(chunk_by_id[next_chunk])
                    next_chunk = chunk_by_id[next_chunk].next_chunk_id
            for chunk in sorted(neighborhood, key=lambda item: item.index):
                if chunk.chunk_id not in seen:
                    seen.add(chunk.chunk_id)
                    selected.append(chunk)
        selected.sort(key=lambda item: (item.filename, item.index))
        return selected

    def decide_files(
        self,
        question: str,
        routed_candidates: Sequence[MetadataRecord],
        matches: Sequence[ChunkMatch],
    ) -> List[str]:
        if not routed_candidates:
            return []

        broad_question = is_broad_question(question)
        score_by_file: Dict[str, float] = {}
        for match in matches[:TOP_CHUNK_K]:
            score_by_file[match.chunk.filename] = score_by_file.get(match.chunk.filename, 0.0) + max(match.score, 0.0)

        if not score_by_file:
            return [routed_candidates[0].file]

        ordered = sorted(score_by_file.items(), key=lambda item: (-item[1], item[0]))
        top_file, top_score = ordered[0]
        if not broad_question:
            return [top_file]

        selected = [top_file]
        for filename, score in ordered[1:]:
            if len(selected) < 2 or score >= top_score * 0.35:
                selected.append(filename)
            if len(selected) >= MAX_ROUTE_FILES:
                break

        if len(selected) < 2:
            for candidate in routed_candidates:
                if candidate.file not in selected:
                    selected.append(candidate.file)
                if len(selected) >= min(2, len(routed_candidates)):
                    break
        return selected[:MAX_ROUTE_FILES]

    def build_evidence_blocks(
        self,
        filenames: Sequence[str],
        selected_chunks: Sequence[Chunk],
        matches: Sequence[ChunkMatch],
        chunks_by_file: Dict[str, List[Chunk]],
    ) -> List[str]:
        selected_by_file: Dict[str, List[Chunk]] = {}
        for chunk in selected_chunks:
            if chunk.filename in filenames:
                selected_by_file.setdefault(chunk.filename, []).append(chunk)

        top_chunk_by_file: Dict[str, Chunk] = {}
        for match in matches:
            top_chunk_by_file.setdefault(match.chunk.filename, match.chunk)

        blocks: List[str] = []
        for filename in filenames:
            chunks = selected_by_file.get(filename, [])
            if not chunks:
                fallback_chunk = top_chunk_by_file.get(filename)
                if fallback_chunk is not None:
                    chunks = [fallback_chunk]
                else:
                    chunks = chunks_by_file.get(filename, [])[:1]

            chunk_lines = [f"[{chunk.section}] {chunk.text}" for chunk in chunks[:4]]
            blocks.append(f"文件: {filename}\n" + "\n".join(chunk_lines))
        return blocks

    def build_multi_file_mixture_blocks(
        self,
        filenames: Sequence[str],
        selected_chunks: Sequence[Chunk],
        matches: Sequence[ChunkMatch],
        chunks_by_file: Dict[str, List[Chunk]],
    ) -> List[str]:
        selected_by_file: Dict[str, List[Chunk]] = {}
        for chunk in selected_chunks:
            if chunk.filename in filenames:
                selected_by_file.setdefault(chunk.filename, []).append(chunk)

        top_chunk_by_file: Dict[str, Chunk] = {}
        for match in matches:
            top_chunk_by_file.setdefault(match.chunk.filename, match.chunk)

        blocks: List[str] = []
        for filename in filenames:
            chunks = selected_by_file.get(filename, [])
            if not chunks:
                fallback_chunk = top_chunk_by_file.get(filename)
                if fallback_chunk is not None:
                    chunks = [fallback_chunk]
                else:
                    chunks = chunks_by_file.get(filename, [])[:1]

            evidence_lines: List[str] = []
            for index, chunk in enumerate(chunks[:4], start=1):
                evidence_lines.append(
                    f"Evidence {index}\nSection: {chunk.section}\nContent: {chunk.text}"
                )
            blocks.append(f"Source file: {filename}\n" + "\n\n".join(evidence_lines))
        return blocks

    def build_procedural_fallback_context(
        self,
        filenames: Sequence[str],
        selected_chunks: Sequence[Chunk],
        matches: Sequence[ChunkMatch],
        chunks_by_file: Dict[str, List[Chunk]],
    ) -> ProceduralFallbackContext:
        selected_by_file: Dict[str, List[Chunk]] = {}
        for chunk in selected_chunks:
            if chunk.filename in filenames:
                selected_by_file.setdefault(chunk.filename, []).append(chunk)

        top_chunk_by_file: Dict[str, Chunk] = {}
        for match in matches:
            top_chunk_by_file.setdefault(match.chunk.filename, match.chunk)

        shared_steps: Dict[str, List[str]] = {
            "classification": [],
            "immediate_action": [],
            "diagnosis": [],
            "escalation": [],
            "recovery": [],
            "verification": [],
            "follow_up": [],
        }
        branch_steps: Dict[str, List[str]] = {}

        def add_shared(role: str, sentence: str) -> None:
            if sentence and sentence not in shared_steps[role]:
                shared_steps[role].append(sentence)

        def should_skip_sentence(section: str, text: str) -> bool:
            lowered = normalize_text(text)
            if len(text) < 10:
                return True
            if any(token in lowered for token in ("文档编号", "版本", "最后更新", "适用范围")):
                return True
            if any(token in normalize_text(section) for token in ("值班职责", "工具与命令参考")):
                return True
            if any(token in lowered for token in ("需熟练掌握", "每周轮换", "两小时巡检", "混合云架构")):
                return True
            if re.fullmatch(r"[一二三四五六七八九十0-9、：:\s]+", text):
                return True
            if text.endswith("SOP") or text.startswith("SRE基础设施 On-Call SOP"):
                return True
            if any(
                lowered.startswith(prefix)
                for prefix in (
                    "一、值班职责",
                    "二、监控指标",
                    "三、常见故障处理",
                    "四、升级流程",
                    "五、禁止操作",
                    "六、工具与命令参考",
                )
            ) and "：" not in text and "需" not in text and "检查" not in text:
                return True
            return False

        def normalize_sentence(section: str, text: str) -> str:
            cleaned = normalize_whitespace(re.sub(r"^[一二三四五六七八九十0-9]+[、：:\s]+", "", text))
            cleaned = normalize_whitespace(re.sub(r"^(值班人员在遇到以下情况时必须升级处理：)", "", cleaned))
            lowered = normalize_text(cleaned)
            if "层面：" in cleaned and any(token in lowered for token in ("cpu", "内存", "磁盘", "自动伸缩", "网络", "dns", "存储", "流水线")):
                cleaned = f"检查{cleaned}"
            if any(token in normalize_text(section) for token in ("升级流程",)) and "升级" not in cleaned and "war room" not in lowered:
                cleaned = f"满足以下任一情况时立即升级：{cleaned}"
            return cleaned

        def classify_role(section: str, text: str) -> str:
            section_lowered = normalize_text(section)
            lowered = normalize_text(text)
            if "升级流程" in section_lowered:
                if any(token in lowered for token in ("核心业务", "数据一致性", "安全相关事件", "十五分钟", "p0")):
                    return "classification"
                return "escalation"
            if "监控指标" in section_lowered:
                if any(token in lowered for token in ("错误率", "成功率", "恢复正常")):
                    return "verification"
                return "diagnosis"
            if "场景" in section_lowered:
                if any(token in lowered for token in ("释放闲置资源", "其他可用区", "申请配额提升", "回滚")):
                    return "recovery"
                return "diagnosis"
            if any(token in lowered for token in ("升级", "war room", "战争室", "负责人", "cto", "架构师", "vp", "持续超过十五分钟")):
                return "escalation"
            if any(token in lowered for token in ("恢复", "释放闲置资源", "申请配额提升", "其他可用区", "临时方案", "回滚", "扩容")):
                return "recovery"
            if any(token in lowered for token in ("验证", "观察", "监控指标", "错误率", "恢复正常", "确认恢复")):
                return "verification"
            if any(token in lowered for token in ("记录", "日志", "复盘", "长期方案", "预警机制", "跟进")):
                return "follow_up"
            if any(
                token in lowered
                for token in ("检查", "查看", "排查", "节点", "etcd", "ingress", "配额", "dns", "pod", "流水线", "api", "第三方", "接口", "cpu", "内存", "磁盘")
            ):
                return "diagnosis"
            if any(token in lowered for token in ("p0", "影响", "核心业务", "数据一致性", "安全相关事件", "故障持续超过十五分钟")):
                return "classification"
            if any(token in lowered for token in ("立即", "优先", "止损", "先确认")):
                return "immediate_action"
            return "diagnosis"

        for filename in filenames:
            chunks = selected_by_file.get(filename, [])
            if not chunks:
                fallback_chunk = top_chunk_by_file.get(filename)
                if fallback_chunk is not None:
                    chunks = [fallback_chunk]
                else:
                    chunks = chunks_by_file.get(filename, [])[:1]

            branch_bucket: List[str] = []
            for chunk in chunks[:4]:
                sentences = [
                    normalize_whitespace(segment)
                    for segment in re.split(r"[。；;!?！？\n]+", chunk.text)
                    if normalize_whitespace(segment)
                ]
                for sentence in sentences[:4]:
                    if sentence.startswith("文件:") or sentence.startswith("Source file:"):
                        continue
                    if should_skip_sentence(chunk.section, sentence):
                        continue
                    normalized_sentence = normalize_sentence(chunk.section, sentence)
                    if should_skip_sentence(chunk.section, normalized_sentence):
                        continue
                    role = classify_role(chunk.section, normalized_sentence)
                    if role in {"classification", "immediate_action", "escalation", "verification", "follow_up"}:
                        add_shared(role, normalized_sentence)
                        continue

                    if role == "diagnosis" and any(
                        token in normalize_text(normalized_sentence)
                        for token in ("配额", "kubernetes", "etcd", "ingress", "流水线", "第三方", "接口", "pod", "节点")
                    ):
                        if normalized_sentence not in branch_bucket:
                            branch_bucket.append(normalized_sentence)
                        continue

                    if role == "recovery" and any(
                        token in normalize_text(normalized_sentence) for token in ("释放闲置资源", "其他可用区", "申请配额提升", "回滚")
                    ):
                        if normalized_sentence not in branch_bucket:
                            branch_bucket.append(normalized_sentence)
                        continue

                    add_shared(role, normalized_sentence)

            if branch_bucket:
                branch_steps[f"如果问题主要落在 {filename} 对应的故障域"] = branch_bucket[:4]

        if not shared_steps["classification"]:
            add_shared("classification", "先判断是否满足 P0 或广域故障条件，并明确当前影响范围、核心业务链路和已知风险。")
        if not shared_steps["immediate_action"]:
            add_shared("immediate_action", "先执行止损动作，确认告警状态、最近变更和受影响范围，再决定下一步排查路径。")
        if not shared_steps["escalation"]:
            add_shared("escalation", "如果短时间内无法恢复或已满足升级条件，立即按对应升级路径联系相关负责人并同步当前判断。")
        if not shared_steps["verification"]:
            add_shared("verification", "处置后持续观察监控、错误率和关键业务指标，确认故障范围已收敛。")
        if not shared_steps["follow_up"]:
            add_shared("follow_up", "记录故障时间线、处置动作、根因判断和后续防御改进项。")

        return ProceduralFallbackContext(shared_steps=shared_steps, branch_steps=branch_steps)

    def render_procedural_fallback_answer(
        self,
        question: str,
        context: ProceduralFallbackContext,
        source_filenames: Sequence[str],
    ) -> str:
        role_labels = {
            "classification": "问题理解",
            "immediate_action": "立即处置",
            "diagnosis": "排查步骤",
            "escalation": "升级/联动",
            "recovery": "恢复步骤",
            "verification": "恢复与验证",
            "follow_up": "后续跟进",
        }
        ordered_roles = (
            "classification",
            "immediate_action",
            "diagnosis",
            "escalation",
            "recovery",
            "verification",
            "follow_up",
        )

        answer_lines = [
            f"问题理解：针对“{question}”，系统结合 {', '.join(source_filenames)} 中的已读取证据整理出以下处置流程。"
        ]

        for role in ordered_roles:
            steps = context.shared_steps.get(role, [])
            if not steps:
                continue

            if role == "classification":
                answer_lines.append(f"{role_labels[role]}：{steps[0]}")
                for extra in steps[1:2]:
                    answer_lines.append(f"- {extra}")
                continue

            answer_lines.append(f"{role_labels[role]}：")
            for index, step in enumerate(steps[:4], start=1):
                answer_lines.append(f"{index}. {step}")

            if role == "diagnosis" and context.branch_steps:
                answer_lines.append("条件分支：")
                for branch_label, branch_items in context.branch_steps.items():
                    answer_lines.append(f"- {branch_label}")
                    for branch_index, branch_step in enumerate(branch_items[:3], start=1):
                        answer_lines.append(f"  {branch_index}. {branch_step}")

        return "\n".join(answer_lines)

    def answer(
        self,
        message: str,
        session_id: str | None = None,
        event_callback: StreamEventCallback | None = None,
    ) -> ChatResponse:
        if not normalize_whitespace(message):
            raise ValueError("Message cannot be empty.")

        actual_session_id = session_id or str(uuid.uuid4())
        history = self.sessions.setdefault(actual_session_id, [])
        trace: List[ToolTraceEvent] = []
        self._emit_stream_event(
            event_callback,
            "turn_started",
            sessionId=actual_session_id,
            message=message,
        )

        metadata_text = self.read_metadata_text_with_trace(trace, event_callback=event_callback)
        metadata_records = load_metadata_from_text(metadata_text)
        route_selection = self.select_route(message, metadata_text, metadata_records)
        documents_by_file = self._read_candidate_documents(
            route_selection.records,
            trace,
            event_callback=event_callback,
        )
        matches, chunks_by_file, chunk_by_id = self._score_read_documents(
            message,
            list(documents_by_file.values()),
        )

        scored_matches = [match for match in matches if match.score > 0]
        if not scored_matches:
            scored_matches = matches[:1]

        selected_chunks = self.expand_neighbors(scored_matches[:TOP_CHUNK_K], chunk_by_id)
        chosen_files = self.decide_files(message, route_selection.records, scored_matches)
        if not chosen_files and route_selection.records:
            chosen_files = [route_selection.records[0].file]

        evidence_blocks = self.build_evidence_blocks(chosen_files, selected_chunks, matches, chunks_by_file)
        log_diagnostic(
            "answer.start",
            sessionId=actual_session_id,
            question=message,
            routeMode=route_selection.mode,
            routeReason=route_selection.reason,
            chosenFiles=chosen_files,
            broadQuestion=is_broad_question(message),
            evidenceBlockCount=len(evidence_blocks),
        )
        attempted_synthesis = "multi" if len(chosen_files) > 1 else "single"
        attempted_timeout = (
            getattr(self.multi_file_synthesizer, "timeout_seconds", None)
            if len(chosen_files) > 1
            else getattr(self.ai_synthesizer, "timeout_seconds", None)
        )
        try:
            if len(chosen_files) > 1:
                mixture_blocks = self.build_multi_file_mixture_blocks(
                    chosen_files,
                    selected_chunks,
                    matches,
                    chunks_by_file,
                )
                answer, used_model = self.multi_file_synthesizer.synthesize(
                    message,
                    mixture_blocks,
                    history,
                    chosen_files,
                )
                mode = "openai-multi-file"
            else:
                answer, used_model = self.ai_synthesizer.synthesize(
                    message,
                    evidence_blocks,
                    history,
                    chosen_files,
                )
                mode = "openai"
        except Exception as exc:
            fallback_mode = (
                "fallback-procedural" if len(chosen_files) > 1 and is_broad_question(message) else "fallback"
            )
            log_diagnostic(
                "answer.synthesis.fallback",
                question=message,
                chosenFiles=chosen_files,
                attemptedSynthesis=attempted_synthesis,
                attemptedTimeoutSeconds=attempted_timeout,
                fallbackMode=fallback_mode,
                **exception_diagnostic_payload(exc),
            )
            if len(chosen_files) > 1 and is_broad_question(message):
                procedural_context = self.build_procedural_fallback_context(
                    chosen_files,
                    selected_chunks,
                    matches,
                    chunks_by_file,
                )
                answer = self.render_procedural_fallback_answer(
                    message,
                    procedural_context,
                    chosen_files,
                )
                used_model = "grounded-fallback-procedural"
                mode = "fallback-procedural"
            else:
                answer, used_model = self.fallback_synthesizer.synthesize(message, evidence_blocks, history, chosen_files)
                mode = "fallback"

        metadata_by_file = {record.file: record for record in metadata_records.values()}
        sources = []
        for filename in chosen_files:
            if filename not in metadata_by_file:
                continue
            record = metadata_by_file[filename]
            sources.append({"filename": filename, "docId": record.document_id})

        log_diagnostic(
            "answer.completed",
            sessionId=actual_session_id,
            routeMode=route_selection.mode,
            mode=mode,
            usedModel=used_model,
            chosenFiles=chosen_files,
            sourceCount=len(sources),
        )
        self._stream_answer_deltas(answer, event_callback)
        history.append(ChatTurn(role="user", content=message))
        history.append(ChatTurn(role="assistant", content=answer, tool_trace=list(trace)))
        self._emit_stream_event(
            event_callback,
            "turn_completed",
            sessionId=actual_session_id,
            answer=answer,
            toolTrace=[
                {
                    "type": event.type,
                    "tool": event.tool,
                    "input": event.input,
                    "outputPreview": event.output_preview,
                }
                for event in trace
            ],
            sources=sources,
            usedModel=used_model,
            mode=mode,
        )

        return ChatResponse(
            session_id=actual_session_id,
            answer=answer,
            tool_trace=trace,
            sources=sources,
            used_model=used_model,
            mode=mode,
        )


def load_default_agent() -> PhaseThreeAgent:
    return PhaseThreeAgent(model_name=DEFAULT_MODEL_NAME)

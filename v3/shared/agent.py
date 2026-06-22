from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import uuid
from typing import Dict, List, Sequence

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
DEFAULT_SYSTEM_PROMPT = (
    "You are an On-Call assistant. Use only the provided grounded evidence and tool trace "
    "to answer. Return clear operational steps and do not invent unsupported procedures."
)


DEPARTMENT_PROFILES: Dict[str, dict[str, List[str]]] = {
    "后端服务": {
        "aliases": ["后端", "服务", "OOM", "服务超时", "降级", "故障分级", "接口超时", "服务挂了"],
        "intent_tags": ["backend", "service", "oom"],
    },
    "数据库 DBA": {
        "aliases": ["数据库", "DBA", "主从延迟", "慢查询", "连接池", "数据恢复", "复制延迟"],
        "intent_tags": ["database"],
    },
    "前端": {
        "aliases": ["前端", "白屏", "CDN 资源", "兼容性", "性能劣化"],
        "intent_tags": ["frontend", "cdn"],
    },
    "SRE": {
        "aliases": ["SRE", "监控", "告警", "容量规划", "故障响应", "K8s", "集群问题", "War Room"],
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
        "aliases": ["QA", "测试", "测试环境", "自动化测试", "发版卡点"],
        "intent_tags": ["qa"],
    },
    "网络 & CDN": {
        "aliases": ["网络", "CDN", "DNS", "DDoS", "节点故障"],
        "intent_tags": ["network", "cdn", "security"],
    },
}


ROUTING_HINTS: Dict[str, List[str]] = {
    "sop-001": ["oom", "内存", "超时", "降级", "故障分级", "后端", "服务"],
    "sop-002": ["数据库", "主从", "慢查询", "连接池", "恢复", "复制"],
    "sop-003": ["前端", "白屏", "兼容", "浏览器", "静态资源", "cdn"],
    "sop-004": ["sre", "k8s", "集群", "告警", "容量", "响应", "p0", "war room"],
    "sop-005": ["安全", "黑客", "入侵", "漏洞", "ddos"],
    "sop-006": ["数据平台", "etl", "spark", "数据管道"],
    "sop-007": ["app", "移动端", "崩溃", "热修复", "推送"],
    "sop-008": ["推荐", "模型", "机器学习", "算法", "推理", "gpu"],
    "sop-009": ["qa", "测试", "自动化", "发版"],
    "sop-010": ["网络", "cdn", "dns", "ddos"],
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
    text: str
    previous_chunk_id: str | None = None
    next_chunk_id: str | None = None


@dataclass
class ChunkMatch:
    chunk: Chunk
    score: float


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


class VisibleTextHTMLParser:
    def __init__(self) -> None:
        from html.parser import HTMLParser
        from html import unescape

        self._unescape = unescape
        self._parser = self._build_parser()
        self._text_parts: List[str] = []
        self._title_parts: List[str] = []
        self._skip_depth = 0
        self._capture_title = False

    def _build_parser(self):
        outer = self

        class Parser(__import__("html.parser").parser.HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=False)

            def handle_starttag(self, tag, attrs):
                tag = tag.lower()
                if tag in {"script", "style", "noscript"}:
                    outer._skip_depth += 1
                elif tag == "title":
                    outer._capture_title = True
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
                    outer._text_parts.append(" ")

            def handle_endtag(self, tag):
                tag = tag.lower()
                if tag in {"script", "style", "noscript"} and outer._skip_depth > 0:
                    outer._skip_depth -= 1
                elif tag == "title":
                    outer._capture_title = False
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
                    outer._text_parts.append(" ")

            def handle_data(self, data):
                if outer._skip_depth > 0:
                    return
                text = outer._unescape(data)
                if outer._capture_title:
                    outer._title_parts.append(text)
                outer._text_parts.append(text)

            def handle_entityref(self, name):
                self.handle_data(outer._unescape(f"&{name};"))

            def handle_charref(self, name):
                self.handle_data(outer._unescape(f"&#{name};"))

        return Parser()

    def feed(self, html: str) -> None:
        self._parser.feed(html)
        self._parser.close()

    @property
    def title(self) -> str:
        return normalize_whitespace("".join(self._title_parts))

    @property
    def text(self) -> str:
        return normalize_whitespace("".join(self._text_parts))


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    from html import unescape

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
    seen = set()
    ordered: List[str] = []
    for intent in intents:
        if intent not in seen:
            seen.add(intent)
            ordered.append(intent)
    return ordered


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


def read_json_file(path: Path) -> list | dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_metadata(metadata_path: Path = DEFAULT_METADATA_PATH) -> Dict[str, MetadataRecord]:
    raw = read_json_file(metadata_path)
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
        profile = DEPARTMENT_PROFILES.get(department, {"aliases": [], "intent_tags": []})
        metadata_by_id[doc_id] = MetadataRecord(
            file=filename,
            document_id=doc_id,
            department=department,
            key_topics=[str(topic) for topic in raw_topics],
            aliases=list(profile["aliases"]),
            intent_tags=list(profile["intent_tags"]),
        )
    return metadata_by_id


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


def load_documents(data_dir: Path = DEFAULT_DATA_DIR, metadata_path: Path = DEFAULT_METADATA_PATH) -> Dict[str, Document]:
    metadata_by_id = load_metadata(metadata_path)
    documents: Dict[str, Document] = {}
    for doc_id, metadata in metadata_by_id.items():
        html_path = data_dir / metadata.file
        if not html_path.exists():
            raise FileNotFoundError(f"Missing SOP file: {html_path}")
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        documents[doc_id] = parse_document(doc_id, html, metadata)
    return documents


def split_into_chunks(document: Document, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> List[Chunk]:
    text = normalize_whitespace(document.plain_text)
    if not text:
        return []

    segments = [segment.strip() for segment in re.split(r"(?= [一二三四五六七八九十]+、)|(?= [场景][一二三四五六七八九十])|(?= [0-9]+\.)", f" {text}") if segment.strip()]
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


class OpenAIAnswerSynthesizer:
    def __init__(self, model_name: str = DEFAULT_MODEL_NAME) -> None:
        self.model_name = model_name
        disabled = os.environ.get("PHASE3_FORCE_FALLBACK", "").strip().lower() in {"1", "true", "yes"}
        self.client = (
            OpenAI(timeout=DEFAULT_OPENAI_TIMEOUT_SECONDS)
            if OpenAI is not None and os.environ.get("OPENAI_API_KEY") and not disabled
            else None
        )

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
        response = self.client.responses.create(
            model=self.model_name,
            input=[
                {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            reasoning={"effort": "medium"},
            text={"verbosity": "medium"},
        )
        return response.output_text.strip(), self.model_name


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
            sentences = [segment.strip() for segment in re.split(r"[。；;!?！？]", block) if segment.strip()]
            for sentence in sentences[:4]:
                if sentence not in bullet_steps:
                    bullet_steps.append(sentence)
        if not bullet_steps:
            bullet_steps.append("未从 SOP 中提取到明确步骤，请检查输入问题或补充上下文。")

        answer_lines = [
            f"问题理解：针对“{question}”，系统结合 {', '.join(source_filenames)} 提取了最相关的 SOP 片段。",
            "立即处置：先确认影响范围、告警状态和当前变更，再执行 SOP 中的临时止损动作。",
            "排查步骤：",
        ]
        for index, step in enumerate(bullet_steps[:6], start=1):
            answer_lines.append(f"{index}. {step}")
        answer_lines.append("升级/联动：如果无法在短时间内定位根因，按 SOP 中的升级路径联系对应团队。")
        answer_lines.append("恢复与验证：执行恢复动作后，持续观察监控、错误率和关键业务指标是否回稳。")
        answer_lines.append("后续跟进：记录处置过程、根因和后续修复项。")
        return "\n".join(answer_lines), "grounded-fallback"


class PhaseThreeAgent:
    def __init__(
        self,
        data_dir: Path = DEFAULT_DATA_DIR,
        metadata_path: Path = DEFAULT_METADATA_PATH,
        model_name: str = DEFAULT_MODEL_NAME,
    ) -> None:
        self.data_dir = data_dir
        self.metadata_path = metadata_path
        self.documents = load_documents(data_dir, metadata_path)
        self.metadata = load_metadata(metadata_path)
        self.chunks: List[Chunk] = []
        self.chunk_by_id: Dict[str, Chunk] = {}
        self.file_tool = FileTool(data_dir)
        self.sessions: Dict[str, List[ChatTurn]] = {}
        self.model_name = model_name
        self.ai_synthesizer = OpenAIAnswerSynthesizer(model_name=model_name)
        self.fallback_synthesizer = GroundedFallbackSynthesizer()
        self._build_chunk_state()
        self._build_routing_state()

    def _build_chunk_state(self) -> None:
        chunks: List[Chunk] = []
        for document in self.documents.values():
            chunks.extend(split_into_chunks(document))
        self.chunks = chunks
        self.chunk_by_id = {chunk.chunk_id: chunk for chunk in chunks}

    def _build_routing_state(self) -> None:
        self.routing_terms: Dict[str, List[str]] = {}
        for doc_id, document in self.documents.items():
            routing_terms = list(ROUTING_HINTS.get(doc_id, []))
            routing_terms.extend(document.key_topics)
            routing_terms.extend(document.aliases)
            routing_terms.append(document.department)
            routing_terms.append(document.title)
            self.routing_terms[doc_id] = routing_terms

    def get_session_history(self, session_id: str) -> List[ChatTurn]:
        return list(self.sessions.get(session_id, []))

    def _score_document_route(self, question: str, document: Document) -> float:
        query_terms = tokenize(question)
        routing_terms = tokenize(" ".join(self.routing_terms[document.id]))
        plain_terms = tokenize(document.plain_text[:1200])
        intents = detect_query_intents(question)
        score = 1.4 * score_overlap(query_terms, routing_terms)
        score += 0.8 * score_overlap(query_terms, plain_terms)
        score += 0.9 * len(set(intents).intersection(document.intent_tags))
        return score

    def route_documents(self, question: str) -> List[Document]:
        ranked = sorted(
            self.documents.values(),
            key=lambda document: (-self._score_document_route(question, document), document.id),
        )
        return ranked[:MAX_ROUTE_FILES]

    def score_chunk(self, question: str, chunk: Chunk) -> float:
        query_terms = tokenize(question)
        chunk_terms = tokenize(chunk.text)
        intents = detect_query_intents(question)
        score = 1.3 * score_overlap(query_terms, chunk_terms)
        score += 0.7 * score_overlap(query_terms, tokenize(" ".join(chunk.key_topics + [chunk.department, chunk.section])))
        score += 0.8 * len(set(intents).intersection(self.documents[chunk.doc_id].intent_tags))
        return score

    def retrieve_chunks(self, question: str) -> List[ChunkMatch]:
        routed_ids = {document.id for document in self.route_documents(question)}
        candidates = [chunk for chunk in self.chunks if chunk.doc_id in routed_ids]
        scored = [ChunkMatch(chunk=chunk, score=self.score_chunk(question, chunk)) for chunk in candidates]
        scored = [item for item in scored if item.score > 0]
        scored.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
        return scored[:TOP_CHUNK_K]

    def expand_neighbors(self, matches: Sequence[ChunkMatch]) -> List[Chunk]:
        selected: List[Chunk] = []
        seen: set[str] = set()
        for match in matches[:TOP_SYNTHESIS_CHUNKS]:
            base_chunk = match.chunk
            neighborhood = [base_chunk]
            previous = base_chunk.previous_chunk_id
            next_chunk = base_chunk.next_chunk_id
            for _ in range(NEIGHBOR_WINDOW):
                if previous and previous in self.chunk_by_id:
                    neighborhood.append(self.chunk_by_id[previous])
                    previous = self.chunk_by_id[previous].previous_chunk_id
                if next_chunk and next_chunk in self.chunk_by_id:
                    neighborhood.append(self.chunk_by_id[next_chunk])
                    next_chunk = self.chunk_by_id[next_chunk].next_chunk_id
            for chunk in sorted(neighborhood, key=lambda item: item.index):
                if chunk.chunk_id not in seen:
                    seen.add(chunk.chunk_id)
                    selected.append(chunk)
        selected.sort(key=lambda item: (item.filename, item.index))
        return selected

    def decide_files(self, selected_chunks: Sequence[Chunk]) -> List[str]:
        counts: Dict[str, int] = {}
        for chunk in selected_chunks:
            counts[chunk.filename] = counts.get(chunk.filename, 0) + 1
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        if not ordered:
            return []
        total = sum(counts.values())
        if ordered[0][1] / max(total, 1) >= 0.8:
            return [ordered[0][0]]
        return [filename for filename, _ in ordered[:MAX_ROUTE_FILES]]

    def read_with_trace(self, filename: str, trace: List[ToolTraceEvent]) -> str:
        trace.append(ToolTraceEvent(type="tool_call", tool="readFile", input=filename))
        content = self.file_tool.read_file(filename)
        preview = normalize_whitespace(content)[:120]
        trace.append(ToolTraceEvent(type="tool_result", tool="readFile", input=filename, output_preview=preview))
        return content

    def build_evidence_blocks(self, filenames: Sequence[str], selected_chunks: Sequence[Chunk]) -> List[str]:
        selected_by_file: Dict[str, List[Chunk]] = {}
        for chunk in selected_chunks:
            if chunk.filename in filenames:
                selected_by_file.setdefault(chunk.filename, []).append(chunk)

        blocks: List[str] = []
        for filename in filenames:
            chunks = sorted(selected_by_file.get(filename, []), key=lambda item: item.index)
            if chunks:
                block = "\n".join(f"[{chunk.section}] {chunk.text}" for chunk in chunks[:4])
            else:
                document = next(document for document in self.documents.values() if document.filename == filename)
                block = document.plain_text[:1200]
            blocks.append(f"文件: {filename}\n{block}")
        return blocks

    def answer(self, message: str, session_id: str | None = None) -> ChatResponse:
        if not normalize_whitespace(message):
            raise ValueError("Message cannot be empty.")

        actual_session_id = session_id or str(uuid.uuid4())
        history = self.sessions.setdefault(actual_session_id, [])
        trace: List[ToolTraceEvent] = []

        self.read_with_trace("document_metadata.json", trace)
        chunk_matches = self.retrieve_chunks(message)
        selected_chunks = self.expand_neighbors(chunk_matches)
        chosen_files = self.decide_files(selected_chunks)

        if not chosen_files:
            routed = self.route_documents(message)
            chosen_files = [document.filename for document in routed[:1]]

        unique_files = []
        for filename in chosen_files:
            if filename not in unique_files:
                unique_files.append(filename)
        chosen_files = unique_files[:MAX_ROUTE_FILES]

        for filename in chosen_files:
            self.read_with_trace(filename, trace)

        evidence_blocks = self.build_evidence_blocks(chosen_files, selected_chunks)
        try:
            answer, used_model = self.ai_synthesizer.synthesize(message, evidence_blocks, history, chosen_files)
            mode = "openai"
        except Exception:
            answer, used_model = self.fallback_synthesizer.synthesize(message, evidence_blocks, history, chosen_files)
            mode = "fallback"

        history.append(ChatTurn(role="user", content=message))
        history.append(ChatTurn(role="assistant", content=answer, tool_trace=list(trace)))

        sources = []
        for filename in chosen_files:
            document = next(document for document in self.documents.values() if document.filename == filename)
            sources.append({"filename": filename, "docId": document.id})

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

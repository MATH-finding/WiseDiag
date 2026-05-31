from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import logging
from pathlib import Path
from math import sqrt
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import BinaryIO
from uuid import uuid4

from fastapi import UploadFile
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session

from app.api.schemas.rag import RagCitation, RagDocumentImportResponse, RagDocumentRecord, RagDocumentUpdateRequest
from app.core.settings import settings
from app.db.session import SessionLocal
from app.modules.knowledge.constants import EMBEDDING_DIMENSIONS
from app.modules.knowledge.models import KnowledgeChunkModel, KnowledgeDocumentModel
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.safety_utils import detect_present_keywords


@dataclass(frozen=True)
class SeedKnowledgeDocument:
    slug: str
    title: str
    topic: str
    section_title: str
    snippet: str
    keywords: tuple[str, ...]
    relevance_reason: str
    special_population: str = ""
    source_kind: str = "seed"
    updated_label: str = "2026-04-09"


@dataclass(frozen=True)
class ParsedPdfPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class ImportChunkDraft:
    page_number: int
    topic: str
    section_title: str
    snippet: str
    keywords_text: str
    relevance_reason: str
    special_population: str
    quality_score: float


@dataclass(frozen=True)
class CitationCandidate:
    score: float
    chunk: KnowledgeChunkModel
    document: KnowledgeDocumentModel
    keyword_hits: tuple[str, ...]


_SEED_KNOWLEDGE: tuple[SeedKnowledgeDocument, ...] = (
    SeedKnowledgeDocument(
        slug="guideline-chest-pain",
        title="基层胸痛首诊与转诊要点（示例知识）",
        topic="胸痛首诊评估",
        section_title="首诊红旗信号",
        snippet="持续胸痛、出汗、胸闷或向肩背放射时，应优先完成生命体征与急危重症评估，必要时尽快转入上级医院进一步处置。",
        keywords=("胸痛", "胸闷", "出汗", "放射痛"),
        relevance_reason="命中胸痛相关关键词，适合优先查看急危重症识别与转诊边界。",
    ),
    SeedKnowledgeDocument(
        slug="guideline-dyspnea",
        title="基层呼吸困难评估与转诊建议（示例知识）",
        topic="呼吸困难评估",
        section_title="风险分层",
        snippet="活动后气促、静息呼吸困难或血氧下降时，应优先判断呼吸衰竭风险，并结合生命体征决定是否需要紧急转诊。",
        keywords=("呼吸困难", "气促", "呼吸急促", "血氧", "SpO2"),
        relevance_reason="命中呼吸困难或氧合相关描述，应优先查看呼吸风险分层证据。",
    ),
    SeedKnowledgeDocument(
        slug="guideline-child-fever",
        title="儿童发热基层处理规范（示例知识）",
        topic="儿童持续高热",
        section_title="持续高热与精神状态观察",
        snippet="儿童持续高热时，应关注精神状态、补液情况、惊厥史及退热后反应；若伴意识改变、抽搐或持续高热不缓解，应尽快进一步评估。",
        keywords=("高热", "持续高热", "发热", "儿童", "惊厥"),
        relevance_reason="命中儿童或高热关键词，适合查看基层发热处理与升级评估依据。",
        special_population="儿童",
    ),
    SeedKnowledgeDocument(
        slug="guideline-pregnancy-respiratory",
        title="孕产妇常见急症识别与转诊建议（示例知识）",
        topic="孕期呼吸道症状",
        section_title="孕期呼吸系统症状",
        snippet="孕期出现持续咳嗽、气促或平卧不适时，应结合孕周、血氧、呼吸频率与产科风险综合评估，必要时联合上级医院或产科进一步处理。",
        keywords=("孕妇", "孕期", "咳嗽", "气促", "平卧不适"),
        relevance_reason="命中孕期与呼吸道症状，应采用更保守的评估和转诊策略。",
        special_population="孕妇",
    ),
    SeedKnowledgeDocument(
        slug="guideline-gi-bleeding",
        title="基层消化道出血初步评估规范（示例知识）",
        topic="消化道出血预警",
        section_title="呕血与便血处理边界",
        snippet="出现呕血或便血时，应立即评估循环稳定性、出血量及伴随症状，并优先考虑紧急处理与转诊，不建议仅在普通门诊路径内继续观察。",
        keywords=("呕血", "便血", "黑便", "消化道出血"),
        relevance_reason="命中消化道出血关键词，应优先查看紧急评估与转诊边界。",
    ),
)

_model: SentenceTransformer | None = None
_model_lock = threading.Lock()
logger = logging.getLogger(__name__)
IMPORT_STATUS_QUEUED = "queued"
IMPORT_STATUS_PARSING = "parsing"
IMPORT_STATUS_EMBEDDING = "embedding"
IMPORT_STATUS_PERSISTING = "persisting"
IMPORT_STATUS_READY = "ready"
IMPORT_STATUS_FAILED = "failed"
IMPORT_STATUS_SUPERSEDED = "superseded"
_import_executor: ThreadPoolExecutor | None = None
WHITESPACE_PATTERN = re.compile(r"\s+")
TEXT_HORIZONTAL_WHITESPACE_PATTERN = re.compile(r"[ \t\f\v]+")
MULTI_BLANK_LINE_PATTERN = re.compile(r"\n{3,}")
SENTENCE_BREAK_PATTERN = re.compile(r"([。！？；])")
SECTION_HEADING_PATTERN = re.compile(r"(第[一二三四五六七八九十百0-9]+[章节篇部分][^\n]{0,40})")
LIST_MARKER_PATTERN = re.compile(r"((?:[一二三四五六七八九十]+、|[0-9]+[\.、]))")
SPLIT_LINE_PATTERN = re.compile(r"\n{1,}")
HEADING_MATCH_PATTERN = re.compile(r"^(第[一二三四五六七八九十百0-9]+[章节篇部分][^。；]{0,40})")
PUNCTUATION_COUNT_PATTERN = re.compile(r"[。！？；]")
LONG_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9:/._-]{12,}")
LEADING_NUMBER_UNDERSCORE_PATTERN = re.compile(r"^\d+_")
NON_ALNUM_CJK_PATTERN = re.compile(r"[^0-9a-z\u4e00-\u9fff]+")
DEFAULT_LOCAL_EMBEDDING_MODEL_PATH = Path("/app/models/paraphrase-multilingual-MiniLM-L12-v2")


def resolve_embedding_model_name() -> str:
    configured_name = settings.embedding_model_name.strip()
    if configured_name and Path(configured_name).exists():
        return configured_name
    if configured_name == "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" and DEFAULT_LOCAL_EMBEDDING_MODEL_PATH.exists():
        return str(DEFAULT_LOCAL_EMBEDDING_MODEL_PATH)
    return configured_name


def get_embedding_model() -> SentenceTransformer:
    global _model
    if _model is None:
        with _model_lock:
            # 双重检查，避免多个线程同时进入时重复加载
            if _model is None:
                _model = SentenceTransformer(resolve_embedding_model_name())
    return _model


def configure_import_executor(executor: ThreadPoolExecutor | None) -> None:
    global _import_executor
    _import_executor = executor


def recover_interrupted_imports() -> None:
    with SessionLocal() as session:
        repository = KnowledgeRepository(session)
        interrupted_documents = repository.list_documents_by_import_statuses(
            [IMPORT_STATUS_QUEUED, IMPORT_STATUS_PARSING, IMPORT_STATUS_EMBEDDING, IMPORT_STATUS_PERSISTING]
        )
        if not interrupted_documents:
            return
        now = datetime.now(timezone.utc)
        for document in interrupted_documents:
            document.import_status = IMPORT_STATUS_FAILED
            document.import_error_message = "导入因服务重启中断，请重新上传。"
            document.import_finished_at = now
            document.is_published = False
            document.is_retrieval_enabled = False
            document.published_at = None
            repository.save_document(document)
        repository.commit()
        logger.warning("Recovered %s interrupted knowledge imports as failed.", len(interrupted_documents))


def submit_import_task(document_slug: str) -> None:
    if _import_executor is None:
        raise RuntimeError("Knowledge import executor is not configured.")
    _import_executor.submit(run_import_job, document_slug)


def _set_document_import_stage(document: KnowledgeDocumentModel, status: str) -> None:
    document.import_status = status
    document.import_error_message = ""
    document.import_started_at = document.import_started_at or datetime.now(timezone.utc)
    if status != IMPORT_STATUS_READY:
        document.import_finished_at = None


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_embedding_model()
    vectors = model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=max(settings.embedding_encode_batch_size, 1),
    )
    return [normalize_embedding_dimension(vector.tolist()) for vector in vectors]


def normalize_embedding_dimension(vector: list[float]) -> list[float]:
    if len(vector) == EMBEDDING_DIMENSIONS:
        return vector

    if len(vector) > EMBEDDING_DIMENSIONS:
        return vector[:EMBEDDING_DIMENSIONS]

    return [*vector, *([0.0] * (EMBEDDING_DIMENSIONS - len(vector)))]


def seed_knowledge(session: Session) -> None:
    if not settings.knowledge_seed_on_startup:
        return

    repository = KnowledgeRepository(session)
    if repository.has_any_documents():
        return

    texts = [build_chunk_text(seed) for seed in _SEED_KNOWLEDGE]
    embeddings = embed_texts(texts)

    for seed, embedding in zip(_SEED_KNOWLEDGE, embeddings, strict=True):
        document = repository.add_document(
            KnowledgeDocumentModel(
                slug=seed.slug,
                title=seed.title,
                normalized_title=normalize_document_title(seed.title),
                category="示例知识",
                tags_text="示例 仅供辅助参考",
                summary=seed.relevance_reason,
                source_kind=seed.source_kind,
                updated_label=seed.updated_label,
                import_status="ready",
                chunk_count=1,
                file_checksum="",
                is_active=True,
                is_published=True,
                is_retrieval_enabled=True,
                published_at=datetime.now(timezone.utc),
            )
        )
        repository.add_chunks(
            [
                KnowledgeChunkModel(
                    document_slug=document.slug,
                    chunk_index=1,
                    page_number=0,
                    topic=seed.topic,
                    section_title=seed.section_title,
                    snippet=seed.snippet,
                    snippet_hash=build_text_checksum(seed.snippet),
                    keywords_text=" ".join(seed.keywords),
                    relevance_reason=seed.relevance_reason,
                    special_population=seed.special_population,
                    quality_score=1.0,
                    embedding=embedding,
                )
            ]
        )

    repository.commit()


def list_knowledge_documents(
    session: Session,
    *,
    search: str = "",
    category: str = "",
    is_published: bool | None = None,
    is_retrieval_enabled: bool | None = None,
    include_unpublished: bool = False,
    offset: int = 0,
    limit: int | None = None,
) -> tuple[list[RagDocumentRecord], int]:
    repository = KnowledgeRepository(session)
    documents = repository.list_documents(
        search=search,
        category=category,
        is_published=is_published,
        is_retrieval_enabled=is_retrieval_enabled,
        published_only=not include_unpublished,
        offset=offset,
        limit=limit,
    )
    total = repository.count_documents(
        search=search,
        category=category,
        is_published=is_published,
        is_retrieval_enabled=is_retrieval_enabled,
        published_only=not include_unpublished,
    )
    return [to_document_record(document) for document in documents], total


def get_knowledge_document(
    session: Session,
    slug: str,
    *,
    include_unpublished: bool = False,
) -> RagDocumentRecord | None:
    repository = KnowledgeRepository(session)
    document = repository.get_document_by_slug(slug)
    if document is None:
        return None
    if not include_unpublished and not document.is_published:
        return None
    return to_document_record(document)


def get_document_file_bytes(session: Session, slug: str) -> tuple[bytes, str] | None:
    """Return (file_bytes, filename) for an uploaded PDF document, or None if not available."""
    repository = KnowledgeRepository(session)
    document = repository.get_document_by_slug(slug)
    if document is None:
        return None
    if document.source_kind != "uploaded_pdf":
        return None
    if not document.file_bytes:
        return None
    filename = document.original_filename or f"{document.slug}.pdf"
    return document.file_bytes, filename


def update_knowledge_document(session: Session, slug: str, payload: RagDocumentUpdateRequest) -> RagDocumentRecord:
    repository = KnowledgeRepository(session)
    document = repository.get_document_by_slug(slug)
    if document is None:
        raise ValueError("知识资料不存在。")

    next_title = (payload.title or document.title).strip()
    if not next_title:
        raise ValueError("资料标题不能为空。")

    title_changed = next_title != document.title
    next_normalized_title = normalize_document_title(next_title)
    if title_changed and document.source_kind == "uploaded_pdf":
        repository.deactivate_uploaded_documents_by_normalized_title(next_normalized_title, exclude_slug=document.slug)

    document.title = next_title
    document.normalized_title = next_normalized_title

    if payload.category is not None:
        document.category = normalize_document_category(payload.category)
    if payload.tags is not None:
        document.tags_text = serialize_document_tags(payload.tags)
    if payload.summary is not None:
        document.summary = normalize_document_summary(payload.summary)
    if payload.is_published is not None:
        document.is_published = payload.is_published
    if payload.is_retrieval_enabled is not None:
        document.is_retrieval_enabled = payload.is_retrieval_enabled

    if document.is_published:
        document.published_at = document.published_at or datetime.now(timezone.utc)
    else:
        document.published_at = None
        document.is_retrieval_enabled = False

    if document.import_status != "ready":
        document.is_retrieval_enabled = False

    repository.save_document(document)
    repository.commit()
    return to_document_record(document)


def delete_knowledge_document(session: Session, slug: str) -> None:
    repository = KnowledgeRepository(session)
    document = repository.get_document_by_slug(slug)
    if document is None:
        raise ValueError("知识资料不存在。")
    repository.delete_chunks_by_document_slug(slug)
    repository.delete_document(document)
    repository.commit()


def import_pdf_document(session: Session, upload_file: UploadFile) -> RagDocumentImportResponse:
    validate_pdf_upload(upload_file)

    repository = KnowledgeRepository(session)
    file_bytes = read_upload_bytes(upload_file)
    if not file_bytes:
        return RagDocumentImportResponse(success=False, message="上传的 PDF 文件为空。")

    file_checksum = build_file_checksum(file_bytes)
    existing_document = repository.get_uploaded_document_by_checksum(file_checksum)
    if existing_document is not None:
        message = "同一份 PDF 已存在，直接复用已有知识文档。"
        if not existing_document.is_active:
            message = "同一份 PDF 已存在，已复用已有历史版本；当前该版本不参与检索。"
        return RagDocumentImportResponse(
            success=True,
            document=to_document_record(existing_document),
            page_count=0,
            chunk_count=existing_document.chunk_count,
            message=message,
        )

    document_title = derive_document_title(upload_file.filename or "")
    normalized_title = normalize_document_title(document_title)
    slug = f"upload-{file_checksum[:12]}"
    now = datetime.now(timezone.utc)
    document = repository.add_document(
        KnowledgeDocumentModel(
            slug=slug,
            title=document_title,
            normalized_title=normalized_title,
            category="",
            tags_text="",
            summary="",
            source_kind="uploaded_pdf",
            updated_label="手动导入",
            original_filename=upload_file.filename or "",
            mime_type=upload_file.content_type or "application/pdf",
            import_status=IMPORT_STATUS_QUEUED,
            import_error_message="",
            chunk_count=0,
            file_checksum=file_checksum,
            file_bytes=file_bytes,
            file_size_bytes=len(file_bytes),
            is_active=True,
            is_published=False,
            is_retrieval_enabled=False,
            published_at=None,
            import_started_at=now,
            import_finished_at=None,
        )
    )
    repository.commit()
    submit_import_task(document.slug)

    return RagDocumentImportResponse(
        success=True,
        document=to_document_record(document),
        page_count=0,
        chunk_count=0,
        message="PDF 已提交导入任务，服务器会在后台继续处理。",
    )


def run_import_job(document_slug: str) -> None:
    with SessionLocal() as session:
        repository = KnowledgeRepository(session)
        document = repository.get_document_by_slug(document_slug)
        if document is None:
            logger.warning("Knowledge import job skipped because document %s was not found.", document_slug)
            return
        if document.import_status in {IMPORT_STATUS_READY, IMPORT_STATUS_SUPERSEDED}:
            return

        try:
            _set_document_import_stage(document, IMPORT_STATUS_PARSING)
            repository.save_document(document)
            repository.commit()

            file_bytes = document.file_bytes or b""
            if not file_bytes:
                raise ValueError("导入文件内容缺失，请重新上传 PDF。")

            pages = parse_pdf_pages(BytesIO(file_bytes))
            if not pages:
                raise ValueError("PDF 未解析到可用文本，请更换更清晰的文本型 PDF。")

            chunk_drafts = build_import_chunks(pages)
            if not chunk_drafts:
                raise ValueError("PDF 文本不足以生成可检索知识片段。")

            combined_snippet_text = " ".join(chunk.snippet for chunk in chunk_drafts[:5])
            inferred_category = infer_category_from_text(combined_snippet_text)

            _set_document_import_stage(document, IMPORT_STATUS_EMBEDDING)
            repository.save_document(document)
            repository.commit()

            embeddings = embed_texts([build_import_chunk_text(document.title, chunk) for chunk in chunk_drafts])

            _set_document_import_stage(document, IMPORT_STATUS_PERSISTING)
            repository.save_document(document)
            repository.commit()

            repository.delete_chunks_by_document_slug(document.slug)
            repository.add_chunks(
                [
                    KnowledgeChunkModel(
                        document_slug=document.slug,
                        chunk_index=index,
                        page_number=chunk.page_number,
                        topic=chunk.topic,
                        section_title=chunk.section_title,
                        snippet=chunk.snippet,
                        snippet_hash=build_text_checksum(chunk.snippet),
                        keywords_text=chunk.keywords_text,
                        relevance_reason=chunk.relevance_reason,
                        special_population=chunk.special_population,
                        quality_score=chunk.quality_score,
                        embedding=embedding,
                    )
                    for index, (chunk, embedding) in enumerate(zip(chunk_drafts, embeddings, strict=True), start=1)
                ]
            )
            document.category = inferred_category
            document.chunk_count = len(chunk_drafts)
            document.import_status = IMPORT_STATUS_READY
            document.import_error_message = ""
            document.import_finished_at = datetime.now(timezone.utc)
            repository.save_document(document)
            repository.deactivate_uploaded_documents_by_normalized_title(document.normalized_title, exclude_slug=document.slug)
            repository.commit()
        except Exception as exc:
            session.rollback()
            failed_document = repository.get_document_by_slug(document_slug)
            if failed_document is None:
                logger.exception("Knowledge import job failed after document %s disappeared.", document_slug)
                return
            failed_document.import_status = IMPORT_STATUS_FAILED
            failed_document.import_error_message = str(exc)
            failed_document.import_finished_at = datetime.now(timezone.utc)
            failed_document.chunk_count = 0
            failed_document.is_published = False
            failed_document.is_retrieval_enabled = False
            failed_document.published_at = None
            repository.delete_chunks_by_document_slug(failed_document.slug)
            repository.save_document(failed_document)
            repository.commit()
            logger.exception("Knowledge import job failed for %s.", document_slug)


def validate_pdf_upload(upload_file: UploadFile) -> None:
    filename = (upload_file.filename or "").lower()
    content_type = (upload_file.content_type or "").lower()
    if not filename.endswith(".pdf"):
        raise ValueError("当前仅支持上传 PDF 文件。")
    if content_type and "pdf" not in content_type:
        raise ValueError("上传文件的 MIME 类型不是 PDF。")


def read_upload_bytes(upload_file: UploadFile) -> bytes:
    upload_file.file.seek(0)
    file_bytes = upload_file.file.read()
    upload_file.file.seek(0)
    return file_bytes if isinstance(file_bytes, bytes) else bytes(file_bytes)


def build_file_checksum(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


def build_text_checksum(text: str) -> str:
    normalized = WHITESPACE_PATTERN.sub(" ", text).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_pdf_pages(file_obj: BinaryIO) -> list[ParsedPdfPage]:
    file_obj.seek(0)
    pages: list[ParsedPdfPage] = []
    reader = PdfReader(file_obj)
    for index, page in enumerate(reader.pages, start=1):
        text = normalize_text(page.extract_text() or "")
        if text:
            pages.append(ParsedPdfPage(page_number=index, text=text))
    file_obj.seek(0)
    return pages


def build_import_chunks(pages: list[ParsedPdfPage]) -> list[ImportChunkDraft]:
    chunks: list[ImportChunkDraft] = []
    for page in pages:
        snippets = build_page_candidate_snippets(page.text)
        for paragraph_index, snippet in enumerate(snippets, start=1):
            chunk = create_import_chunk(page.page_number, paragraph_index, snippet)
            if chunk is not None:
                chunks.append(chunk)

    merged_chunks = merge_similar_chunks(chunks)
    if len(merged_chunks) <= 1 and sum(len(page.text) for page in pages) >= 700:
        fallback_chunks: list[ImportChunkDraft] = []
        for page in pages:
            for paragraph_index, snippet in enumerate(split_text_windows(page.text, window_size=660, overlap=120), start=1):
                chunk = create_import_chunk(page.page_number, paragraph_index, snippet)
                if chunk is not None:
                    fallback_chunks.append(chunk)
        if len(fallback_chunks) > len(merged_chunks):
            return fallback_chunks

    return merged_chunks


def build_page_candidate_snippets(text: str) -> list[str]:
    segments = collapse_short_segments(split_pdf_paragraphs(text))
    if len(segments) < 2 and len(text) >= 500:
        fallback = split_text_windows(text, window_size=660, overlap=120)
        if len(fallback) > len(segments):
            return fallback
    return segments or split_text_windows(text, window_size=660, overlap=120) or [WHITESPACE_PATTERN.sub(" ", text).strip()]


def split_pdf_paragraphs(text: str) -> list[str]:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = SENTENCE_BREAK_PATTERN.sub(r"\1\n", normalized)
    normalized = SECTION_HEADING_PATTERN.sub(r"\n\1\n", normalized)
    normalized = LIST_MARKER_PATTERN.sub(r"\n\1", normalized)
    normalized = TEXT_HORIZONTAL_WHITESPACE_PATTERN.sub(" ", normalized)
    normalized = MULTI_BLANK_LINE_PATTERN.sub("\n\n", normalized)
    return [normalize_chunk_snippet(part) for part in SPLIT_LINE_PATTERN.split(normalized) if normalize_chunk_snippet(part)]


def collapse_short_segments(
    segments: list[str],
    *,
    min_chars: int = 160,
    ideal_chars: int = 420,
    max_chars: int = 760,
) -> list[str]:
    collapsed: list[str] = []
    buffer = ""

    for segment in segments:
        snippet = normalize_chunk_snippet(segment)
        if not snippet:
            continue
        if len(snippet) > max_chars:
            if buffer:
                collapsed.append(buffer.strip())
                buffer = ""
            collapsed.extend(split_text_windows(snippet, window_size=max_chars, overlap=100))
            continue
        if not buffer:
            buffer = snippet
            continue

        candidate = f"{buffer} {snippet}".strip()
        if len(buffer) < min_chars or len(candidate) <= ideal_chars:
            buffer = candidate
            continue

        collapsed.append(buffer.strip())
        buffer = snippet

    if buffer:
        collapsed.append(buffer.strip())

    return [segment for segment in collapsed if len(segment) >= 80]


def split_text_windows(text: str, *, window_size: int, overlap: int) -> list[str]:
    normalized = WHITESPACE_PATTERN.sub(" ", text).strip()
    if not normalized:
        return []
    if len(normalized) <= window_size:
        return [normalized]

    windows: list[str] = []
    start = 0
    min_boundary = max(160, window_size - 180)

    while start < len(normalized):
        end = min(len(normalized), start + window_size)
        if end < len(normalized):
            boundary = find_window_boundary(normalized, start + min_boundary, end)
            if boundary > start:
                end = boundary
        snippet = normalized[start:end].strip(" ，,；;。")
        if snippet:
            windows.append(snippet)
        if end >= len(normalized):
            break
        next_start = max(end - overlap, start + 1)
        if next_start <= start:
            next_start = end
        start = next_start

    return windows


def find_window_boundary(text: str, search_start: int, search_end: int) -> int:
    punctuation_candidates = [text.rfind(marker, search_start, search_end) for marker in ("。", "；", "！", "？")]
    boundary = max(punctuation_candidates)
    if boundary != -1:
        return boundary + 1
    whitespace_boundary = text.rfind(" ", search_start, search_end)
    if whitespace_boundary != -1:
        return whitespace_boundary
    return search_end


def create_import_chunk(page_number: int, paragraph_index: int, paragraph: str) -> ImportChunkDraft | None:
    snippet = normalize_chunk_snippet(paragraph)[:1600]
    if len(snippet) < 80:
        return None

    quality_score = evaluate_chunk_quality(snippet)
    if quality_score < 0.35:
        return None

    topic = infer_topic(snippet)
    section_title = infer_section_title(snippet, page_number, paragraph_index)
    keywords = extract_keywords(snippet)
    return ImportChunkDraft(
        page_number=page_number,
        topic=topic,
        section_title=section_title,
        snippet=snippet,
        keywords_text=" ".join(keywords),
        relevance_reason="来自导入 PDF 的文本切块，可作为后续 grounded answer 与 citations 的来源。",
        special_population=infer_special_population(snippet),
        quality_score=round(quality_score, 2),
    )


def normalize_chunk_snippet(text: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", text).strip()


def infer_section_title(text: str, page_number: int, paragraph_index: int) -> str:
    heading_match = HEADING_MATCH_PATTERN.match(text)
    if heading_match:
        return heading_match.group(1)
    return f"第 {page_number} 页 / 段落 {paragraph_index}"


def evaluate_chunk_quality(text: str) -> float:
    score = 0.0
    if len(text) >= 80:
        score += 0.15
    if len(text) >= 160:
        score += 0.15
    if len(PUNCTUATION_COUNT_PATTERN.findall(text)) >= 2:
        score += 0.1
    if any(keyword in text for keyword in ["指南", "推荐", "处理", "诊疗", "转诊", "评估"]):
        score += 0.3
    if any(keyword in text for keyword in ["胸痛", "呼吸", "咳嗽", "发热", "腹痛", "腹泻", "高血压", "糖尿病"]):
        score += 0.2
    if "来源" in text or "http" in text or "www." in text:
        score -= 0.15
    if len(LONG_TOKEN_PATTERN.findall(text)) > 2:
        score -= 0.2
    return max(score, 0.0)


def merge_similar_chunks(chunks: list[ImportChunkDraft]) -> list[ImportChunkDraft]:
    merged: list[ImportChunkDraft] = []
    for chunk in chunks:
        if (
            merged
            and merged[-1].page_number == chunk.page_number
            and merged[-1].topic == chunk.topic
            and len(merged[-1].snippet) < 260
            and len(chunk.snippet) < 260
            and len(merged[-1].snippet) + len(chunk.snippet) <= 720
        ):
            previous = merged[-1]
            merged[-1] = ImportChunkDraft(
                page_number=previous.page_number,
                topic=previous.topic,
                section_title=previous.section_title,
                snippet=f"{previous.snippet} {chunk.snippet}"[:1800],
                keywords_text=" ".join(dict.fromkeys((previous.keywords_text + " " + chunk.keywords_text).split())),
                relevance_reason=previous.relevance_reason,
                special_population=previous.special_population or chunk.special_population,
                quality_score=max(previous.quality_score, chunk.quality_score),
            )
            continue
        merged.append(chunk)
    return merged


def infer_topic(text: str) -> str:
    if "胸痛" in text:
        return "胸痛相关导入知识"
    if "呼吸困难" in text or "气促" in text:
        return "呼吸困难相关导入知识"
    if "咳嗽" in text:
        return "咳嗽相关导入知识"
    if "急性上呼吸道感染" in text or "上呼吸道感染" in text or "咽痛" in text or "流涕" in text:
        return "上呼吸道感染相关导入知识"
    if "发热" in text or "高热" in text:
        return "发热相关导入知识"
    if "腹痛" in text:
        return "腹痛相关导入知识"
    if "腹泻" in text:
        return "腹泻相关导入知识"
    if "高血压" in text:
        return "高血压相关导入知识"
    if "糖尿病" in text:
        return "糖尿病相关导入知识"
    if "孕" in text:
        return "孕产相关导入知识"
    return "导入医学知识"


def infer_category_from_text(text: str) -> str:
    """Infer a broad category label from document text content."""
    scores: dict[str, int] = {}

    category_rules: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("心血管系统", ("胸痛", "心悸", "心率", "心电图", "冠心病", "心肌", "心功能", "血压", "高血压", "心律失常")),
        ("呼吸系统", ("呼吸困难", "气促", "咳嗽", "咳痰", "喘息", "肺炎", "支气管", "哮喘", "慢阻肺", "血氧", "SpO2", "上呼吸道感染", "咽痛", "流涕")),
        ("消化系统", ("腹痛", "腹泻", "呕吐", "呕血", "便血", "黑便", "消化不良", "胃痛", "肝功能", "胃肠")),
        ("内分泌代谢", ("糖尿病", "血糖", "甲状腺", "甲亢", "甲减", "血脂", "代谢综合征")),
        ("神经系统", ("头痛", "头晕", "意识改变", "抽搐", "惊厥", "脑卒中", "偏瘫", "麻木")),
        ("儿童妇幼", ("儿童", "幼儿", "婴儿", "孕妇", "孕期", "孕产妇", "围产", "新生儿")),
        ("感染与传染", ("发热", "高热", "感染", "传染病", "病毒", "细菌", "疫苗")),
        ("急救与重症", ("休克", "昏迷", "心肺复苏", "急危重症", "抢救", "转诊")),
    )

    for category, keywords in category_rules:
        scores[category] = sum(1 for kw in keywords if kw in text)

    if scores:
        best_category = max(scores, key=scores.get)
        if scores[best_category] >= 2:
            return best_category

    return "综合临床指南"


def infer_special_population(text: str) -> str:
    if "儿童" in text:
        return "儿童"
    if "孕妇" in text or "孕期" in text or "孕产" in text:
        return "孕妇"
    if "老人" in text or "老年" in text:
        return "老人"
    return ""


def extract_keywords(text: str) -> list[str]:
    candidates = [
        "胸痛",
        "胸闷",
        "出汗",
        "呼吸困难",
        "气促",
        "咳嗽",
        "上呼吸道感染",
        "咽痛",
        "流涕",
        "发热",
        "高热",
        "抽搐",
        "意识改变",
        "呕血",
        "便血",
        "黑便",
        "血氧",
        "SpO2",
        "孕妇",
        "儿童",
        "老人",
        "腹痛",
        "腹泻",
        "高血压",
        "糖尿病",
        "转诊",
        "评估",
        "诊疗",
        "推荐",
        "处理",
    ]
    return [keyword for keyword in candidates if keyword in text]


def derive_document_title(filename: str) -> str:
    if not filename:
        return f"导入指南 {uuid4().hex[:6]}"

    title = filename.rsplit(".", 1)[0].strip()
    title = LEADING_NUMBER_UNDERSCORE_PATTERN.sub("", title)
    title = title.replace("_来源整理版", "")
    title = title.replace("_", " ")
    return title or f"导入指南 {uuid4().hex[:6]}"


def normalize_document_title(title: str) -> str:
    normalized = title.strip().lower()
    normalized = normalized.replace("来源整理版", "")
    normalized = NON_ALNUM_CJK_PATTERN.sub("", normalized)
    return normalized


def normalize_document_category(category: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", category).strip()[:60]


def normalize_document_summary(summary: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", summary).strip()[:4000]


def normalize_document_tag(tag: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", tag).strip()


def serialize_document_tags(tags: list[str]) -> str:
    normalized_tags: list[str] = []
    seen: set[str] = set()
    for tag in tags:
        normalized_tag = normalize_document_tag(tag)
        if not normalized_tag:
            continue
        lowered = normalized_tag.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        normalized_tags.append(normalized_tag[:30])
        if len(normalized_tags) >= 12:
            break
    return " | ".join(normalized_tags)


def deserialize_document_tags(tags_text: str) -> list[str]:
    if not tags_text:
        return []
    return [tag for tag in (normalize_document_tag(part) for part in tags_text.split("|")) if tag]


def build_chunk_text(seed: SeedKnowledgeDocument) -> str:
    return " ".join(
        part
        for part in [seed.title, seed.topic, seed.section_title, seed.snippet, " ".join(seed.keywords), seed.special_population]
        if part
    )


def build_import_chunk_text(document_title: str, chunk: ImportChunkDraft) -> str:
    return " ".join(
        part
        for part in [document_title, chunk.topic, chunk.section_title, chunk.snippet, chunk.keywords_text, chunk.special_population]
        if part
    )


def normalize_text(text: str) -> str:
    normalized = text.replace("\x00", " ")
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = TEXT_HORIZONTAL_WHITESPACE_PATTERN.sub(" ", normalized)
    normalized = MULTI_BLANK_LINE_PATTERN.sub("\n\n", normalized)
    return normalized.strip()


def retrieve_citations(session: Session, query_text: str, special_population: str, top_k: int) -> list[RagCitation]:
    repository = KnowledgeRepository(session)
    chunks = repository.list_chunks()
    if not chunks:
        return []

    documents_by_slug = {document.slug: document for document in repository.list_documents()}
    query_vector = embed_texts([query_text])[0]
    uploaded_candidates: list[CitationCandidate] = []
    seed_candidates: list[CitationCandidate] = []

    for chunk in chunks:
        document = documents_by_slug.get(chunk.document_slug)
        if document is None:
            continue
        if not document.is_published:
            continue
        if not document.is_retrieval_enabled:
            continue
        if document.import_status != "ready":
            continue

        keyword_hits = tuple(detect_present_keywords(query_text, tuple(part for part in chunk.keywords_text.split() if part)))
        similarity = cosine_similarity(query_vector, chunk.embedding)
        special_population_bonus = 0.08 if special_population and special_population == chunk.special_population else 0.0
        topic_bonus = 0.08 if any(keyword in chunk.topic for keyword in keyword_hits) else 0.0
        source_bonus = 0.18 if document.source_kind == "uploaded_pdf" else 0.0
        quality_bonus = min(chunk.quality_score, 1.0) * 0.08
        score = similarity + (0.05 * len(keyword_hits)) + special_population_bonus + topic_bonus + source_bonus + quality_bonus
        candidate = CitationCandidate(score=score, chunk=chunk, document=document, keyword_hits=keyword_hits)

        if document.source_kind == "uploaded_pdf":
            uploaded_candidates.append(candidate)
        else:
            seed_candidates.append(candidate)

    selected = pick_diverse_candidates(uploaded_candidates, top_k=top_k, min_score=0.22)
    if len(selected) < top_k:
        selected.extend(
            pick_diverse_candidates(
                seed_candidates,
                top_k=top_k - len(selected),
                min_score=0.18,
                seen_hashes={candidate.chunk.snippet_hash for candidate in selected},
                doc_counts=count_selected_documents(selected),
            )
        )
    if not selected:
        selected = pick_diverse_candidates(uploaded_candidates + seed_candidates, top_k=top_k, min_score=0.0)

    return [to_rag_citation(candidate) for candidate in selected]


def pick_diverse_candidates(
    candidates: list[CitationCandidate],
    *,
    top_k: int,
    min_score: float,
    seen_hashes: set[str] | None = None,
    doc_counts: dict[str, int] | None = None,
) -> list[CitationCandidate]:
    selected: list[CitationCandidate] = []
    used_hashes = set(seen_hashes or set())
    per_document_counts = dict(doc_counts or {})

    for candidate in sorted(candidates, key=lambda item: item.score, reverse=True):
        if candidate.score < min_score:
            continue
        snippet_hash = candidate.chunk.snippet_hash or build_text_checksum(candidate.chunk.snippet)
        if snippet_hash in used_hashes:
            continue
        if per_document_counts.get(candidate.document.slug, 0) >= 2:
            continue
        selected.append(candidate)
        used_hashes.add(snippet_hash)
        per_document_counts[candidate.document.slug] = per_document_counts.get(candidate.document.slug, 0) + 1
        if len(selected) >= top_k:
            break

    return selected


def count_selected_documents(candidates: list[CitationCandidate]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for candidate in candidates:
        counts[candidate.document.slug] = counts.get(candidate.document.slug, 0) + 1
    return counts


def to_rag_citation(candidate: CitationCandidate) -> RagCitation:
    page_suffix = f" 页码：{candidate.chunk.page_number}。" if candidate.chunk.page_number > 0 else ""
    keyword_suffix = f" 命中词：{' / '.join(candidate.keyword_hits)}。" if candidate.keyword_hits else ""
    return RagCitation(
        topic=candidate.chunk.topic,
        source_title=candidate.document.title,
        source_kind=candidate.document.source_kind,
        page_number=candidate.chunk.page_number,
        section_title=candidate.chunk.section_title,
        snippet=candidate.chunk.snippet,
        relevance_reason=(
            f"{candidate.chunk.relevance_reason} 来源类型：{candidate.document.source_kind}。"
            f" 语义相似度：{candidate.score:.2f}。{page_suffix}{keyword_suffix}"
        ).strip(),
    )


def to_document_record(document: KnowledgeDocumentModel) -> RagDocumentRecord:
    created_at = document.created_at.astimezone(timezone.utc) if document.created_at else None
    updated_at = document.updated_at.astimezone(timezone.utc) if document.updated_at else None
    published_at = document.published_at.astimezone(timezone.utc) if document.published_at else None
    import_started_at = document.import_started_at.astimezone(timezone.utc) if document.import_started_at else None
    import_finished_at = document.import_finished_at.astimezone(timezone.utc) if document.import_finished_at else None
    return RagDocumentRecord(
        id=document.id,
        slug=document.slug,
        title=document.title,
        category=document.category,
        tags=deserialize_document_tags(document.tags_text),
        summary=document.summary,
        source_kind=document.source_kind,
        updated_label=document.updated_label,
        original_filename=document.original_filename,
        mime_type=document.mime_type,
        import_status=document.import_status,
        import_error_message=document.import_error_message,
        chunk_count=document.chunk_count,
        file_size_bytes=getattr(document, "file_size_bytes", 0) or 0,
        is_active=document.is_active,
        is_published=document.is_published,
        is_retrieval_enabled=document.is_retrieval_enabled,
        published_at=published_at.isoformat() if published_at else "",
        import_started_at=import_started_at.isoformat() if import_started_at else "",
        import_finished_at=import_finished_at.isoformat() if import_finished_at else "",
        created_at=created_at.isoformat() if created_at else "",
        updated_at=updated_at.isoformat() if updated_at else "",
    )


def cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right, strict=False))
    left_norm = sqrt(sum(value * value for value in left))
    right_norm = sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)

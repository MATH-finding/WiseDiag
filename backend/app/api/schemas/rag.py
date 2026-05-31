from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class RagQueryRequest(BaseModel):
    clinical_question: str = Field(min_length=1, max_length=400)
    patient_context: str = Field(default="", max_length=2000)
    special_population: str = Field(default="", max_length=20)


class RagCitation(BaseModel):
    topic: str
    source_title: str
    source_kind: str = ""
    page_number: int = 0
    section_title: str
    snippet: str
    relevance_reason: str


class RagDocumentRecord(BaseModel):
    id: int
    slug: str
    title: str
    category: str = ""
    tags: list[str] = Field(default_factory=list)
    summary: str = ""
    source_kind: str
    updated_label: str
    original_filename: str
    mime_type: str
    import_status: str
    import_error_message: str = ""
    chunk_count: int
    file_size_bytes: int = 0
    is_active: bool = True
    is_published: bool = False
    is_retrieval_enabled: bool = False
    published_at: str = ""
    import_started_at: str = ""
    import_finished_at: str = ""
    created_at: str
    updated_at: str


class RagDocumentUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=60)
    tags: list[str] | None = None
    summary: str | None = Field(default=None, max_length=4000)
    is_published: bool | None = None
    is_retrieval_enabled: bool | None = None


class RagDocumentImportResponse(BaseModel):
    success: bool
    document: RagDocumentRecord | None = None
    page_count: int = 0
    chunk_count: int = 0
    message: str = ""


class RagDocumentListResponse(BaseModel):
    items: list[RagDocumentRecord]
    total: int
    page: int
    page_size: int


class RagQueryResponse(BaseModel):
    status: Literal["ok", "insufficient_evidence"]
    summary: str
    grounded_answer: str
    answer_model: str = Field(default="")
    used_model_fallback: bool = False
    matched_topics: list[str]
    citations: list[RagCitation]
    safety_note: str
    disclaimer: str = Field(
        default="仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。",
    )

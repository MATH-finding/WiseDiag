from __future__ import annotations

import re

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.modules.knowledge.models import KnowledgeChunkModel, KnowledgeDocumentModel


NON_ALNUM_CJK_PATTERN = re.compile(r"[^0-9a-z\u4e00-\u9fff]+")
WHITESPACE_PATTERN = re.compile(r"\s+")


class KnowledgeRepository:
    def __init__(self, session: Session):
        self._session = session

    def list_documents(
        self,
        *,
        search: str = "",
        category: str = "",
        is_published: bool | None = None,
        is_retrieval_enabled: bool | None = None,
        published_only: bool = False,
        offset: int = 0,
        limit: int | None = None,
    ) -> list[KnowledgeDocumentModel]:
        statement = select(KnowledgeDocumentModel)

        if published_only:
            statement = statement.where(KnowledgeDocumentModel.is_published.is_(True))
        if is_published is not None:
            statement = statement.where(KnowledgeDocumentModel.is_published.is_(is_published))
        if is_retrieval_enabled is not None:
            statement = statement.where(KnowledgeDocumentModel.is_retrieval_enabled.is_(is_retrieval_enabled))
        if category:
            statement = statement.where(KnowledgeDocumentModel.category == category.strip())

        normalized_search = normalize_search_value(search)
        if normalized_search:
            like_value = f"%{normalized_search}%"
            statement = statement.where(
                KnowledgeDocumentModel.title.ilike(like_value)
                | KnowledgeDocumentModel.normalized_title.ilike(like_value)
                | KnowledgeDocumentModel.category.ilike(like_value)
                | KnowledgeDocumentModel.tags_text.ilike(like_value)
                | KnowledgeDocumentModel.summary.ilike(like_value)
                | KnowledgeDocumentModel.original_filename.ilike(like_value)
            )

        statement = statement.order_by(KnowledgeDocumentModel.updated_at.desc(), KnowledgeDocumentModel.id.desc())

        if offset > 0:
            statement = statement.offset(offset)
        if limit is not None and limit > 0:
            statement = statement.limit(limit)

        return list(self._session.scalars(statement).all())

    def has_any_documents(self) -> bool:
        return self._session.scalar(select(KnowledgeDocumentModel.id).limit(1)) is not None

    def count_documents(
        self,
        *,
        search: str = "",
        category: str = "",
        is_published: bool | None = None,
        is_retrieval_enabled: bool | None = None,
        published_only: bool = False,
    ) -> int:
        statement = select(KnowledgeDocumentModel.id)

        if published_only:
            statement = statement.where(KnowledgeDocumentModel.is_published.is_(True))
        if is_published is not None:
            statement = statement.where(KnowledgeDocumentModel.is_published.is_(is_published))
        if is_retrieval_enabled is not None:
            statement = statement.where(KnowledgeDocumentModel.is_retrieval_enabled.is_(is_retrieval_enabled))
        if category:
            statement = statement.where(KnowledgeDocumentModel.category == category.strip())

        normalized_search = normalize_search_value(search)
        if normalized_search:
            like_value = f"%{normalized_search}%"
            statement = statement.where(
                KnowledgeDocumentModel.title.ilike(like_value)
                | KnowledgeDocumentModel.normalized_title.ilike(like_value)
                | KnowledgeDocumentModel.category.ilike(like_value)
                | KnowledgeDocumentModel.tags_text.ilike(like_value)
                | KnowledgeDocumentModel.summary.ilike(like_value)
                | KnowledgeDocumentModel.original_filename.ilike(like_value)
            )

        return len(list(self._session.scalars(statement).all()))

    def list_categories(self, *, published_only: bool = False) -> list[str]:
        statement = select(KnowledgeDocumentModel.category).where(KnowledgeDocumentModel.category != "")
        if published_only:
            statement = statement.where(KnowledgeDocumentModel.is_published.is_(True))
        rows = self._session.scalars(statement.order_by(KnowledgeDocumentModel.category.asc())).all()
        return list(dict.fromkeys(category.strip() for category in rows if category and category.strip()))

    def list_active_documents(self) -> list[KnowledgeDocumentModel]:
        statement = select(KnowledgeDocumentModel).where(KnowledgeDocumentModel.is_active.is_(True)).order_by(
            KnowledgeDocumentModel.created_at.desc(), KnowledgeDocumentModel.id.desc()
        )
        return list(self._session.scalars(statement).all())

    def get_document_by_slug(self, slug: str) -> KnowledgeDocumentModel | None:
        statement = select(KnowledgeDocumentModel).where(KnowledgeDocumentModel.slug == slug)
        return self._session.scalar(statement)

    def get_uploaded_document_by_checksum(self, checksum: str) -> KnowledgeDocumentModel | None:
        if not checksum:
            return None
        statement = (
            select(KnowledgeDocumentModel)
            .where(KnowledgeDocumentModel.source_kind == "uploaded_pdf")
            .where(KnowledgeDocumentModel.file_checksum == checksum)
            .order_by(KnowledgeDocumentModel.created_at.desc(), KnowledgeDocumentModel.id.desc())
        )
        return self._session.scalar(statement)

    def list_documents_by_import_statuses(self, statuses: list[str]) -> list[KnowledgeDocumentModel]:
        normalized_statuses = [status.strip() for status in statuses if status.strip()]
        if not normalized_statuses:
            return []
        statement = (
            select(KnowledgeDocumentModel)
            .where(KnowledgeDocumentModel.import_status.in_(normalized_statuses))
            .order_by(KnowledgeDocumentModel.created_at.desc(), KnowledgeDocumentModel.id.desc())
        )
        return list(self._session.scalars(statement).all())

    def list_uploaded_documents_by_normalized_title(self, normalized_title: str) -> list[KnowledgeDocumentModel]:
        if not normalized_title:
            return []
        statement = (
            select(KnowledgeDocumentModel)
            .where(KnowledgeDocumentModel.source_kind == "uploaded_pdf")
            .where(KnowledgeDocumentModel.normalized_title == normalized_title)
            .order_by(KnowledgeDocumentModel.created_at.desc(), KnowledgeDocumentModel.id.desc())
        )
        matched = list(self._session.scalars(statement).all())
        if matched:
            return matched

        legacy_statement = (
            select(KnowledgeDocumentModel)
            .where(KnowledgeDocumentModel.source_kind == "uploaded_pdf")
            .where(KnowledgeDocumentModel.normalized_title == "")
            .order_by(KnowledgeDocumentModel.created_at.desc(), KnowledgeDocumentModel.id.desc())
        )
        legacy_documents = list(self._session.scalars(legacy_statement).all())
        fallback_matches: list[KnowledgeDocumentModel] = []
        for document in legacy_documents:
            document_normalized_title = normalize_title_value(document.title)
            if document_normalized_title != normalized_title:
                continue
            document.normalized_title = document_normalized_title
            fallback_matches.append(document)

        if fallback_matches:
            self._session.flush()
        return fallback_matches

    def deactivate_uploaded_documents_by_normalized_title(self, normalized_title: str, *, exclude_slug: str = "") -> None:
        for document in self.list_uploaded_documents_by_normalized_title(normalized_title):
            if exclude_slug and document.slug == exclude_slug:
                continue
            document.is_active = False
            document.is_published = False
            document.is_retrieval_enabled = False
            document.published_at = None
            if document.import_status == "ready":
                document.import_status = "superseded"
                document.import_error_message = ""
                document.import_finished_at = document.import_finished_at or document.updated_at or document.created_at
            self._session.flush()

    def add_document(self, document: KnowledgeDocumentModel) -> KnowledgeDocumentModel:
        self._session.add(document)
        self._session.flush()
        return document

    def save_document(self, document: KnowledgeDocumentModel) -> KnowledgeDocumentModel:
        self._session.add(document)
        self._session.flush()
        return document

    def delete_document(self, document: KnowledgeDocumentModel) -> None:
        self._session.delete(document)
        self._session.flush()

    def delete_chunks_by_document_slug(self, slug: str) -> None:
        self._session.execute(delete(KnowledgeChunkModel).where(KnowledgeChunkModel.document_slug == slug))
        self._session.flush()

    def add_chunks(self, chunks: list[KnowledgeChunkModel]) -> None:
        self._session.add_all(chunks)
        self._session.flush()

    def list_chunks(self) -> list[KnowledgeChunkModel]:
        statement = select(KnowledgeChunkModel).order_by(KnowledgeChunkModel.id.asc())
        return list(self._session.scalars(statement).all())

    def commit(self) -> None:
        self._session.commit()


def normalize_title_value(title: str) -> str:
    normalized = title.strip().lower()
    normalized = normalized.replace("来源整理版", "")
    normalized = NON_ALNUM_CJK_PATTERN.sub("", normalized)
    return normalized


def normalize_search_value(search: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", search).strip()

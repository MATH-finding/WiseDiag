from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps.auth import require_permission_dependency
from app.api.deps.rate_limit import limiter
from app.api.schemas.rag import (
    RagDocumentImportResponse,
    RagDocumentListResponse,
    RagDocumentRecord,
    RagDocumentUpdateRequest,
    RagQueryRequest,
    RagQueryResponse,
)
from app.db.session import get_db_session
from app.modules.audit.models import AuditAction
from app.modules.audit.service import record_audit_log
from app.modules.auth.service import AuthenticatedUser
from app.modules.knowledge.service import (
    delete_knowledge_document,
    get_document_file_bytes,
    get_knowledge_document,
    import_pdf_document,
    list_knowledge_documents,
    update_knowledge_document,
)
from app.modules.rag.service import query_guideline_evidence, stream_rag_query

router = APIRouter(prefix="/rag")
DbSession = Annotated[Session, Depends(get_db_session)]
RagUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("rag.use"))]
RagLibraryReader = Annotated[AuthenticatedUser, Depends(require_permission_dependency("rag.library.read"))]
RagLibraryManager = Annotated[AuthenticatedUser, Depends(require_permission_dependency("rag.library.manage"))]


@router.post("/query", response_model=RagQueryResponse)
@limiter.limit("30/minute")
def query_rag(request: Request, payload: RagQueryRequest, _: RagUser) -> RagQueryResponse:
    return query_guideline_evidence(payload)


@router.post("/stream-query")
@limiter.limit("30/minute")
async def stream_query_rag(request: Request, payload: RagQueryRequest, _: RagUser) -> StreamingResponse:
    """流式RAG查询接口，实时返回检索和生成结果"""
    return StreamingResponse(
        stream_rag_query(payload),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用Nginx缓冲
        }
    )


@router.get("/documents", response_model=RagDocumentListResponse)
def read_rag_documents(
    db_session: DbSession,
    current_user: RagLibraryReader,
    search: str = Query(default="", max_length=120),
    category: str = Query(default="", max_length=60),
    published: bool | None = Query(default=None),
    retrieval_enabled: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> RagDocumentListResponse:
    include_unpublished = "rag.library.manage" in current_user.permission_codes
    offset = (page - 1) * page_size
    items, total = list_knowledge_documents(
        db_session,
        search=search,
        category=category,
        is_published=published if include_unpublished else None,
        is_retrieval_enabled=retrieval_enabled if include_unpublished else None,
        include_unpublished=include_unpublished,
        offset=offset,
        limit=page_size,
    )
    return RagDocumentListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/documents/{slug}", response_model=RagDocumentRecord)
def read_rag_document(
    slug: str,
    db_session: DbSession,
    current_user: RagLibraryReader,
) -> RagDocumentRecord:
    include_unpublished = "rag.library.manage" in current_user.permission_codes
    document = get_knowledge_document(db_session, slug, include_unpublished=include_unpublished)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="知识资料不存在。")
    return document


@router.get("/documents/{slug}/download")
def download_rag_document(
    slug: str,
    db_session: DbSession,
    _: RagLibraryReader,
) -> Response:
    result = get_document_file_bytes(db_session, slug)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF 文件不存在或该资料无可下载版本。",
        )
    file_bytes, filename = result
    encoded_filename = quote(filename, safe='')
    return Response(
        content=file_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
            "Content-Length": str(len(file_bytes)),
        },
    )


@router.patch("/documents/{slug}", response_model=RagDocumentRecord)
def patch_rag_document(
    slug: str,
    payload: RagDocumentUpdateRequest,
    db_session: DbSession,
    current_user: RagLibraryManager,
    request: Request,
) -> RagDocumentRecord:
    try:
        result = update_knowledge_document(db_session, slug, payload)
        action = AuditAction.KNOWLEDGE_PUBLISH if payload.is_published is not None else AuditAction.KNOWLEDGE_UPDATE
        record_audit_log(
            db_session,
            action=action,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="knowledge_document",
            target_id=slug,
            detail={"title": result.title, "category": result.category},
            ip_address=_get_client_ip(request),
        )
        return result
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if "不存在" in detail else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc


@router.delete("/documents/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def remove_rag_document(
    slug: str,
    db_session: DbSession,
    current_user: RagLibraryManager,
    request: Request,
) -> None:
    try:
        delete_knowledge_document(db_session, slug)
        record_audit_log(
            db_session,
            action=AuditAction.KNOWLEDGE_DELETE,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="knowledge_document",
            target_id=slug,
            ip_address=_get_client_ip(request),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/documents/import", response_model=RagDocumentImportResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/10minutes")
def import_rag_document(
    request: Request,
    db_session: DbSession,
    current_user: RagLibraryManager,
    file: UploadFile = File(...),
) -> RagDocumentImportResponse:
    try:
        result = import_pdf_document(db_session, file)
        document = result.document
        record_audit_log(
            db_session,
            action=AuditAction.KNOWLEDGE_IMPORT,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="knowledge_document",
            target_id=document.slug if document is not None else "",
            detail={"title": document.title if document is not None else "", "filename": file.filename},
            ip_address=_get_client_ip(request),
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""

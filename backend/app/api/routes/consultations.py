from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps.auth import require_permission_dependency
from app.api.schemas.consultations import ConsultationCreateRequest, ConsultationQueueRecord, ConsultationRecord, ConsultationReviewRequest
from app.db.session import get_db_session
from app.modules.audit.models import AuditAction
from app.modules.audit.service import record_audit_log
from app.modules.auth.service import AuthenticatedUser
from app.modules.consultations.pdf_export import (
    ConsultationPdfExportUnavailableError,
    generate_consultation_pdf,
)
from app.modules.consultations.service import (
    ConsultationNotFoundError,
    ConsultationReviewValidationError,
    count_review_queue,
    create_consultation,
    get_consultation_with_patient,
    get_review_queue,
    list_consultations,
    review_consultation,
)
from app.modules.patients.service import PatientNotFoundError

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]
ReadingUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("consultations.read"))]
ReviewingUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("consultations.review"))]


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


@router.get("/patients/{patient_id}/consultations", response_model=list[ConsultationRecord])
def read_consultations(patient_id: str, db_session: DbSession, _: ReadingUser) -> list[ConsultationRecord]:
    try:
        return list_consultations(db_session, patient_id)
    except PatientNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/consultations/review-queue", response_model=list[ConsultationQueueRecord])
def read_review_queue(
    db_session: DbSession,
    _: ReadingUser,
    status_filter: str = Query("pending", alias="status"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[ConsultationQueueRecord]:
    if status_filter not in {"pending", "reviewed", "needs_followup"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid review status")
    return get_review_queue(db_session, status_filter, limit=limit, offset=offset)


@router.get("/consultations/review-queue/count")
def read_review_queue_count(
    db_session: DbSession,
    _: ReadingUser,
    status_filter: str = Query("pending", alias="status"),
) -> dict[str, int | str]:
    if status_filter not in {"pending", "reviewed", "needs_followup"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid review status")
    return {"status": status_filter, "count": count_review_queue(db_session, status_filter)}


@router.post("/consultations/{consultation_id}/export-pdf")
def export_consultation_pdf(consultation_id: str, db_session: DbSession, _: ReadingUser) -> StreamingResponse:
    consultation, patient = get_consultation_with_patient(db_session, consultation_id)
    if consultation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consultation not found")

    try:
        pdf_content = generate_consultation_pdf(consultation, patient)
    except ConsultationPdfExportUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    patient_name = patient.patient_name.strip() if patient and patient.patient_name else "patient"
    timestamp = consultation.created_at.strftime("%Y%m%d") if consultation.created_at else "unknown"
    display_patient_name = "".join(
        char for char in patient_name if char not in {'\\', '/', ':', '*', '?', '"', '<', '>', '|'}
    ).strip() or "patient"
    ascii_patient_name = "".join(
        char for char in display_patient_name if char.isascii() and (char.isalnum() or char in {"_", "-"})
    ) or "patient"
    filename = f"consultation_{display_patient_name}_{timestamp}.pdf"
    ascii_filename = f"consultation_{ascii_patient_name}_{timestamp}.pdf"
    content_disposition = (
        f'attachment; filename="{ascii_filename}"; '
        f"filename*=UTF-8''{quote(filename)}"
    )

    return StreamingResponse(
        iter([pdf_content]),
        media_type="application/pdf",
        headers={"Content-Disposition": content_disposition},
    )


@router.post("/patients/{patient_id}/consultations", response_model=ConsultationRecord, status_code=status.HTTP_201_CREATED)
def create_consultation_record(
    patient_id: str,
    payload: ConsultationCreateRequest,
    db_session: DbSession,
    current_user: Annotated[AuthenticatedUser, Depends(require_permission_dependency("patients.write"))],
    request: Request,
) -> ConsultationRecord:
    try:
        result = create_consultation(db_session, patient_id, payload)
        record_audit_log(
            db_session,
            action=AuditAction.CONSULTATION_SUBMIT,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="consultation",
            target_id=result.id,
            detail={"chief_complaint": payload.chief_complaint[:80]},
            ip_address=_get_client_ip(request),
        )
        return result
    except PatientNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.patch("/consultations/{consultation_id}/review", response_model=ConsultationRecord)
def review_consultation_record(
    consultation_id: str,
    payload: ConsultationReviewRequest,
    db_session: DbSession,
    current_user: ReviewingUser,
    request: Request,
) -> ConsultationRecord:
    try:
        result = review_consultation(
            db_session,
            consultation_id,
            payload,
            reviewer_id=current_user.id,
            reviewer_name=current_user.display_name,
        )
        record_audit_log(
            db_session,
            action=AuditAction.CONSULTATION_REVIEW,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="consultation",
            target_id=consultation_id,
            detail={"disposition": payload.review_disposition, "review_note": payload.review_note[:100]},
            ip_address=_get_client_ip(request),
        )
        return result
    except ConsultationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ConsultationReviewValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

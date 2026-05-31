from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps.auth import require_permission_dependency
from app.api.schemas.patients import PatientCreateRequest, PatientRecord, PatientUpdateRequest
from app.db.session import get_db_session
from app.modules.audit.models import AuditAction
from app.modules.audit.service import record_audit_log
from app.modules.auth.service import AuthenticatedUser
from app.modules.patients.service import (
    PatientNotFoundError,
    create_patient,
    delete_patient,
    list_patients,
    update_patient,
)

router = APIRouter(prefix="/patients")
DbSession = Annotated[Session, Depends(get_db_session)]
ReadingUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("patients.read"))]
WritingUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("patients.write"))]


@router.get("", response_model=list[PatientRecord])
def read_patients(
    db_session: DbSession,
    _: ReadingUser,
    request: Request,
    search: str = Query(default="", max_length=100),
) -> list[PatientRecord]:
    return list_patients(db_session, search)


@router.post("", response_model=PatientRecord, status_code=status.HTTP_201_CREATED)
def create_patient_record(
    payload: PatientCreateRequest,
    db_session: DbSession,
    current_user: WritingUser,
    request: Request,
) -> PatientRecord:
    result = create_patient(db_session, payload)
    record_audit_log(
        db_session,
        action=AuditAction.PATIENT_CREATE,
        user_id=current_user.id,
        user_name=current_user.display_name,
        target_type="patient",
        target_id=result.id,
        detail={"patient_name": result.patient_name},
        ip_address=_get_client_ip(request),
    )
    return result


@router.patch("/{patient_id}", response_model=PatientRecord)
def update_patient_record(
    patient_id: str,
    payload: PatientUpdateRequest,
    db_session: DbSession,
    current_user: WritingUser,
    request: Request,
) -> PatientRecord:
    try:
        result = update_patient(db_session, patient_id, payload)
        record_audit_log(
            db_session,
            action=AuditAction.PATIENT_UPDATE,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="patient",
            target_id=result.id,
            detail={"patient_name": result.patient_name},
            ip_address=_get_client_ip(request),
        )
        return result
    except PatientNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient_record(
    patient_id: str,
    db_session: DbSession,
    current_user: WritingUser,
    request: Request,
) -> Response:
    try:
        delete_patient(db_session, patient_id)
        record_audit_log(
            db_session,
            action=AuditAction.PATIENT_DELETE,
            user_id=current_user.id,
            user_name=current_user.display_name,
            target_type="patient",
            target_id=patient_id,
            ip_address=_get_client_ip(request),
        )
    except PatientNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""

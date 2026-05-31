from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.api.schemas.consultations import ConsultationCreateRequest, ConsultationQueueRecord, ConsultationRecord, ConsultationReviewRequest
from app.modules.consultations.models import ConsultationModel
from app.modules.consultations.repository import ConsultationRepository
from app.modules.patients.models import PatientModel
from app.modules.patients.repository import PatientRepository
from app.modules.patients.service import PatientNotFoundError

_REVIEW_STATUS_BY_DISPOSITION = {
    "accept": "reviewed",
    "accept_with_edits": "reviewed",
    "needs_followup": "needs_followup",
}


class ConsultationNotFoundError(Exception):
    pass


class ConsultationReviewValidationError(Exception):
    pass


def list_consultations(session: Session, patient_id: str) -> list[ConsultationRecord]:
    _ensure_patient_exists(session, patient_id)
    repository = ConsultationRepository(session)
    return [_to_consultation_record(consultation) for consultation in repository.list_by_patient(patient_id)]


def get_review_queue(session: Session, review_status: str, *, limit: int, offset: int) -> list[ConsultationQueueRecord]:
    repository = ConsultationRepository(session)
    consultations = repository.list_by_review_status(review_status, limit=limit, offset=offset)
    patient_ids = {c.patient_id for c in consultations}
    patients_by_id = {p.id: p for p in PatientRepository(session).list_by_ids(list(patient_ids))}
    return [_to_queue_record(c, patients_by_id.get(c.patient_id)) for c in consultations]


def count_review_queue(session: Session, review_status: str) -> int:
    repository = ConsultationRepository(session)
    return repository.count_by_review_status(review_status)


def get_consultation_with_patient(session: Session, consultation_id: str) -> tuple[ConsultationModel | None, PatientModel | None]:
    repository = ConsultationRepository(session)
    consultation = repository.get(consultation_id)
    if consultation is None:
        return None, None
    patient = PatientRepository(session).get(consultation.patient_id)
    return consultation, patient


def create_consultation(
    session: Session,
    patient_id: str,
    payload: ConsultationCreateRequest,
) -> ConsultationRecord:
    patient = _ensure_patient_exists(session, patient_id)
    repository = ConsultationRepository(session)
    consultation = ConsultationModel(
        id=str(uuid4()),
        patient_id=patient.id,
        **_normalize_consultation_data(payload.model_dump()),
    )
    return _to_consultation_record(repository.add(consultation))


def review_consultation(
    session: Session,
    consultation_id: str,
    payload: ConsultationReviewRequest,
    *,
    reviewer_id: str,
    reviewer_name: str,
) -> ConsultationRecord:
    repository = ConsultationRepository(session)
    consultation = _get_consultation(repository, consultation_id)
    normalized_payload = _normalize_review_data(payload.model_dump())

    consultation.review_disposition = normalized_payload["review_disposition"]
    consultation.review_status = _REVIEW_STATUS_BY_DISPOSITION[consultation.review_disposition]
    consultation.review_note = normalized_payload["review_note"]
    consultation.reviewed_by_doctor_id = reviewer_id
    consultation.reviewed_by_doctor_name = reviewer_name
    consultation.reviewed_at = datetime.now(timezone.utc)

    return _to_consultation_record(repository.save(consultation))


def _ensure_patient_exists(session: Session, patient_id: str) -> PatientModel:
    patient = PatientRepository(session).get(patient_id)
    if patient is None:
        raise PatientNotFoundError(f"Patient {patient_id} not found")
    return patient


def _get_consultation(repository: ConsultationRepository, consultation_id: str) -> ConsultationModel:
    consultation = repository.get(consultation_id)
    if consultation is None:
        raise ConsultationNotFoundError(f"Consultation {consultation_id} not found")
    return consultation


def _to_consultation_record(consultation: ConsultationModel) -> ConsultationRecord:
    created_at = consultation.created_at.astimezone(timezone.utc) if consultation.created_at else None
    reviewed_at = consultation.reviewed_at.astimezone(timezone.utc) if consultation.reviewed_at else None
    return ConsultationRecord(
        id=consultation.id,
        patient_id=consultation.patient_id,
        created_at=created_at.isoformat() if created_at else "",
        age_snapshot=consultation.age_snapshot or "",
        gender_snapshot=consultation.gender_snapshot or "",
        special_population=consultation.special_population or "",
        chief_complaint=consultation.chief_complaint or "",
        present_illness=consultation.present_illness or "",
        past_history=consultation.past_history or "",
        allergy_history=consultation.allergy_history or "",
        medication_history=consultation.medication_history or "",
        vital_signs=consultation.vital_signs or "",
        chronic_tags=consultation.chronic_tags or [],
        doctor_note=consultation.doctor_note or "",
        visit_date=consultation.visit_date or "",
        risk_level=consultation.risk_level or "",
        detected_flags=consultation.detected_flags or [],
        referral_suggestion=consultation.referral_suggestion or "",
        safety_note=consultation.safety_note or "",
        disclaimer=consultation.disclaimer or "",
        review_status=consultation.review_status or "pending",
        review_disposition=consultation.review_disposition or "",
        review_note=consultation.review_note or "",
        reviewed_by_doctor_id=consultation.reviewed_by_doctor_id or "",
        reviewed_by_doctor_name=consultation.reviewed_by_doctor_name or "",
        reviewed_at=reviewed_at.isoformat() if reviewed_at else "",
    )


def _to_queue_record(consultation: ConsultationModel, patient: PatientModel | None) -> ConsultationQueueRecord:
    base = _to_consultation_record(consultation)
    waiting_label = ""
    if consultation.created_at:
        delta = datetime.now(timezone.utc) - consultation.created_at
        hours = int(delta.total_seconds() // 3600)
        if hours < 1:
            waiting_label = "< 1 小时"
        elif hours < 24:
            waiting_label = f"{hours} 小时"
        else:
            days = hours // 24
            waiting_label = f"{days} 天"
    return ConsultationQueueRecord(
        **base.model_dump(),
        patient_name=patient.patient_name if patient else "",
        waiting_duration_label=waiting_label,
    )


def _normalize_consultation_data(data: dict[str, object]) -> dict[str, object]:
    normalized_data: dict[str, object] = {}

    for key, value in data.items():
        if key in {"chronic_tags", "detected_flags"}:
            normalized_data[key] = _normalize_tags(value)
            continue

        if isinstance(value, str):
            normalized_data[key] = value.strip()
            continue

        normalized_data[key] = value

    return normalized_data


def _normalize_review_data(data: dict[str, object]) -> dict[str, str]:
    normalized_data = _normalize_consultation_data(data)
    review_disposition = normalized_data.get("review_disposition")
    review_note = normalized_data.get("review_note", "")

    if not isinstance(review_disposition, str) or review_disposition not in _REVIEW_STATUS_BY_DISPOSITION:
        raise ConsultationReviewValidationError("Invalid review disposition")

    if not isinstance(review_note, str):
        raise ConsultationReviewValidationError("Review note must be a string")

    return {
        "review_disposition": review_disposition,
        "review_note": review_note,
    }


def _normalize_tags(value: object) -> list[str]:
    if not isinstance(value, list):
        return []

    normalized_tags = [tag.strip() for tag in value if isinstance(tag, str) and tag.strip()]
    return list(dict.fromkeys(normalized_tags))

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas.system import (
    HealthResponse,
    SystemAnalyticsResponse,
    SystemOverviewResponse,
)
from app.db.session import get_db_session
from app.modules.consultations.repository import ConsultationRepository
from app.modules.knowledge.repository import KnowledgeRepository
from app.modules.patients.repository import PatientRepository

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("/health", response_model=HealthResponse)
def read_health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/system/overview", response_model=SystemOverviewResponse)
def read_system_overview(db_session: DbSession) -> SystemOverviewResponse:
    patient_repository = PatientRepository(db_session)
    consultation_repository = ConsultationRepository(db_session)
    knowledge_repository = KnowledgeRepository(db_session)

    return SystemOverviewResponse(
        patient_count=patient_repository.count(),
        consultation_count=consultation_repository.count_all(),
        pending_review_count=consultation_repository.count_by_review_status("pending"),
        reviewed_count=consultation_repository.count_by_review_status("reviewed"),
        high_risk_consultation_count=consultation_repository.count_by_risk_level_keyword("高"),
        active_knowledge_document_count=len(knowledge_repository.list_active_documents()),
    )


@router.get("/system/analytics", response_model=SystemAnalyticsResponse)
def read_system_analytics(db_session: DbSession) -> SystemAnalyticsResponse:
    consultation_repository = ConsultationRepository(db_session)
    patient_repository = PatientRepository(db_session)

    daily_consultations = consultation_repository.get_daily_consultations(days=30)
    risk_distribution = consultation_repository.get_risk_distribution()
    review_throughput = {
        "pending": consultation_repository.count_by_review_status("pending"),
        "reviewed": consultation_repository.count_by_review_status("reviewed"),
        "needs_followup": consultation_repository.count_by_review_status("needs_followup"),
    }

    total = consultation_repository.count_all()
    referral_count = consultation_repository.count_referrals()
    referral_rate = round(referral_count / total, 4) if total > 0 else 0.0

    top_complaints = consultation_repository.get_top_chief_complaints(limit=5)

    recent_consultations = consultation_repository.get_recent_consultations(limit=5)
    patient_ids = [c.patient_id for c in recent_consultations]
    patient_map = patient_repository.get_by_id_map(patient_ids)

    recent_summaries = []
    for c in recent_consultations:
        patient = patient_map.get(c.patient_id)
        recent_summaries.append({
            "id": c.id,
            "patient_name": patient.patient_name if patient else "未知患者",
            "chief_complaint": c.chief_complaint,
            "risk_level": c.risk_level,
            "created_at": c.created_at.isoformat() if c.created_at else "",
        })

    return SystemAnalyticsResponse(
        daily_consultations=[
            {"date": d["date"], "count": d["count"]} for d in daily_consultations
        ],
        risk_distribution={
            "high": risk_distribution["high"],
            "medium": risk_distribution["medium"],
            "low": risk_distribution["low"],
        },
        review_throughput={
            "pending": review_throughput["pending"],
            "reviewed": review_throughput["reviewed"],
            "needs_followup": review_throughput["needs_followup"],
        },
        referral_rate=referral_rate,
        top_chief_complaints=[
            {"complaint": c["complaint"], "count": c["count"]} for c in top_complaints
        ],
        recent_consultations=recent_summaries,
    )

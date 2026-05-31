from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.modules.consultations.models import ConsultationModel


class ConsultationRepository:
    def __init__(self, session: Session):
        self._session = session

    def list_by_patient(self, patient_id: str) -> list[ConsultationModel]:
        statement = (
            select(ConsultationModel)
            .where(ConsultationModel.patient_id == patient_id)
            .order_by(ConsultationModel.created_at.desc(), ConsultationModel.id.desc())
        )
        return list(self._session.scalars(statement).all())

    def list_by_review_status(self, review_status: str, *, limit: int, offset: int) -> list[ConsultationModel]:
        priority_order = case(
            (ConsultationModel.risk_level.ilike("%高%"), 0),
            (ConsultationModel.risk_level.ilike("%中%"), 1),
            else_=2,
        )
        statement = (
            select(ConsultationModel)
            .where(ConsultationModel.review_status == review_status)
            .order_by(priority_order.asc(), ConsultationModel.created_at.asc(), ConsultationModel.id.asc())
            .offset(offset)
            .limit(limit)
        )
        return list(self._session.scalars(statement).all())

    def count_all(self) -> int:
        return len(list(self._session.scalars(select(ConsultationModel.id)).all()))

    def count_by_review_status(self, review_status: str) -> int:
        statement = select(ConsultationModel.id).where(ConsultationModel.review_status == review_status)
        return len(list(self._session.scalars(statement).all()))

    def count_by_risk_level_keyword(self, keyword: str) -> int:
        statement = select(ConsultationModel.id).where(ConsultationModel.risk_level.ilike(f"%{keyword}%"))
        return len(list(self._session.scalars(statement).all()))

    def get(self, consultation_id: str) -> ConsultationModel | None:
        return self._session.get(ConsultationModel, consultation_id)

    def add(self, consultation: ConsultationModel) -> ConsultationModel:
        self._session.add(consultation)
        self._session.commit()
        self._session.refresh(consultation)
        return consultation

    def save(self, consultation: ConsultationModel) -> ConsultationModel:
        self._session.add(consultation)
        self._session.commit()
        self._session.refresh(consultation)
        return consultation

    def get_daily_consultations(self, days: int = 30) -> list[dict[str, Any]]:
        """Get daily consultation counts for the last N days."""
        start_date = datetime.now(timezone.utc) - timedelta(days=days)
        statement = (
            select(
                func.date(ConsultationModel.created_at).label("date"),
                func.count(ConsultationModel.id).label("count"),
            )
            .where(ConsultationModel.created_at >= start_date)
            .group_by(func.date(ConsultationModel.created_at))
            .order_by(func.date(ConsultationModel.created_at))
        )
        results = self._session.execute(statement).all()
        return [{"date": str(row.date), "count": row.count} for row in results]

    def get_risk_distribution(self) -> dict[str, int]:
        """Get distribution of consultations by risk level."""
        statement = (
            select(
                case(
                    (ConsultationModel.risk_level.ilike("%高%"), "high"),
                    (ConsultationModel.risk_level.ilike("%中%"), "medium"),
                    else_="low",
                ).label("risk"),
                func.count(ConsultationModel.id).label("count"),
            )
            .group_by("risk")
        )
        results = self._session.execute(statement).all()
        distribution = {"high": 0, "medium": 0, "low": 0}
        for row in results:
            if row.risk in distribution:
                distribution[row.risk] = row.count
        return distribution

    def get_top_chief_complaints(self, limit: int = 5) -> list[dict[str, Any]]:
        """Get most common chief complaints."""
        statement = (
            select(
                ConsultationModel.chief_complaint.label("complaint"),
                func.count(ConsultationModel.id).label("count"),
            )
            .where(ConsultationModel.chief_complaint != "")
            .group_by(ConsultationModel.chief_complaint)
            .order_by(func.count(ConsultationModel.id).desc())
            .limit(limit)
        )
        results = self._session.execute(statement).all()
        return [{"complaint": row.complaint, "count": row.count} for row in results]

    def get_recent_consultations(self, limit: int = 5) -> list[ConsultationModel]:
        """Get most recent consultations."""
        statement = (
            select(ConsultationModel)
            .order_by(ConsultationModel.created_at.desc())
            .limit(limit)
        )
        return list(self._session.scalars(statement).all())

    def count_referrals(self) -> int:
        """Count consultations with referral suggestions."""
        statement = select(ConsultationModel.id).where(
            ConsultationModel.referral_suggestion != ""
        )
        return len(list(self._session.scalars(statement).all()))

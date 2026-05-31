from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.patients.models import PatientModel


class PatientRepository:
    def __init__(self, session: Session):
        self._session = session

    def list(self, search: str = "") -> list[PatientModel]:
        statement = select(PatientModel).order_by(PatientModel.id)
        normalized_search = search.strip()

        if normalized_search:
            pattern = f"%{normalized_search}%"
            statement = statement.where(
                or_(
                    PatientModel.id.ilike(pattern),
                    PatientModel.patient_name.ilike(pattern),
                )
            )

        return list(self._session.scalars(statement).all())

    def list_by_ids(self, patient_ids: list[str]) -> list[PatientModel]:
        if not patient_ids:
            return []
        statement = select(PatientModel).where(PatientModel.id.in_(patient_ids)).order_by(PatientModel.id)
        return list(self._session.scalars(statement).all())

    def get(self, patient_id: str) -> PatientModel | None:
        return self._session.get(PatientModel, patient_id)

    def count(self) -> int:
        return len(self._session.scalars(select(PatientModel.id)).all())

    def add(self, patient: PatientModel) -> PatientModel:
        self._session.add(patient)
        self._session.commit()
        self._session.refresh(patient)
        return patient

    def add_many(self, patients: list[PatientModel]) -> None:
        self._session.add_all(patients)
        self._session.commit()

    def delete(self, patient: PatientModel) -> None:
        self._session.delete(patient)
        self._session.commit()

    def get_by_id_map(self, patient_ids: list[str]) -> dict[str, PatientModel]:
        """Get a map of patient_id -> PatientModel for the given IDs."""
        if not patient_ids:
            return {}
        statement = select(PatientModel).where(PatientModel.id.in_(patient_ids))
        results = self._session.scalars(statement).all()
        return {p.id: p for p in results}

    def save(self, patient: PatientModel) -> PatientModel:
        self._session.add(patient)
        self._session.commit()
        self._session.refresh(patient)
        return patient

    def get_next_patient_number(self) -> int:
        patient_ids = self._session.scalars(select(PatientModel.id)).all()
        next_number = max((self._extract_patient_number(patient_id) for patient_id in patient_ids), default=0) + 1
        return next_number

    @staticmethod
    def _extract_patient_number(patient_id: str) -> int:
        if not patient_id.startswith("P-"):
            return 0

        numeric_part = patient_id[2:]
        return int(numeric_part) if numeric_part.isdigit() else 0

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ConsultationModel(Base):
    __tablename__ = "consultations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    patient_id: Mapped[str] = mapped_column(
        ForeignKey("patients.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    age_snapshot: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    gender_snapshot: Mapped[str] = mapped_column(String(10), default="", nullable=False)
    special_population: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    chief_complaint: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    present_illness: Mapped[str] = mapped_column(Text, default="", nullable=False)
    past_history: Mapped[str] = mapped_column(Text, default="", nullable=False)
    allergy_history: Mapped[str] = mapped_column(Text, default="", nullable=False)
    medication_history: Mapped[str] = mapped_column(Text, default="", nullable=False)
    vital_signs: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    chronic_tags: Mapped[list[str]] = mapped_column(ARRAY(String(80)), default=list, nullable=False)
    doctor_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    visit_date: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    risk_level: Mapped[str] = mapped_column(String(100), default="", nullable=False)
    detected_flags: Mapped[list[str]] = mapped_column(ARRAY(String(120)), default=list, nullable=False)
    referral_suggestion: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    safety_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    disclaimer: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    review_disposition: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    review_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewed_by_doctor_id: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    reviewed_by_doctor_name: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

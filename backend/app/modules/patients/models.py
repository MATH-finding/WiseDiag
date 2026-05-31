from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PatientModel(Base):
    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    patient_name: Mapped[str] = mapped_column(String(80), nullable=False)
    age: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    gender: Mapped[str] = mapped_column(String(10), default="", nullable=False)
    special_population: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    chief_complaint: Mapped[str] = mapped_column(String(400), default="", nullable=False)
    present_illness: Mapped[str] = mapped_column(Text, default="", nullable=False)
    past_history: Mapped[str] = mapped_column(Text, default="", nullable=False)
    allergy_history: Mapped[str] = mapped_column(Text, default="", nullable=False)
    medication_history: Mapped[str] = mapped_column(Text, default="", nullable=False)
    vital_signs: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    chronic_tags: Mapped[list[str]] = mapped_column(ARRAY(String(80)), default=list, nullable=False)
    last_visit: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    last_doctor_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

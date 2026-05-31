from typing import Literal

from pydantic import BaseModel, Field

ConsultationReviewStatus = Literal["pending", "reviewed", "needs_followup"]
ConsultationReviewDisposition = Literal["accept", "accept_with_edits", "needs_followup"]
ConsultationReviewDispositionValue = Literal["", "accept", "accept_with_edits", "needs_followup"]


class ConsultationRecord(BaseModel):
    id: str
    patient_id: str
    created_at: str
    age_snapshot: str = Field(default="", max_length=20)
    gender_snapshot: str = Field(default="", max_length=10)
    special_population: str = Field(default="", max_length=20)
    chief_complaint: str = Field(default="", max_length=400)
    present_illness: str = Field(default="", max_length=2000)
    past_history: str = Field(default="", max_length=1000)
    allergy_history: str = Field(default="", max_length=1000)
    medication_history: str = Field(default="", max_length=1000)
    vital_signs: str = Field(default="", max_length=500)
    chronic_tags: list[str] = Field(default_factory=list)
    doctor_note: str = Field(default="", max_length=1000)
    visit_date: str = Field(default="", max_length=20)
    risk_level: str = Field(default="", max_length=100)
    detected_flags: list[str] = Field(default_factory=list)
    referral_suggestion: str = Field(default="", max_length=500)
    safety_note: str = Field(default="", max_length=1000)
    disclaimer: str = Field(
        default="仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。",
        max_length=200,
    )
    review_status: ConsultationReviewStatus = "pending"
    review_disposition: ConsultationReviewDispositionValue = ""
    review_note: str = Field(default="", max_length=1000)
    reviewed_by_doctor_id: str = Field(default="", max_length=64)
    reviewed_by_doctor_name: str = Field(default="", max_length=80)
    reviewed_at: str = Field(default="")


class ConsultationQueueRecord(ConsultationRecord):
    patient_name: str = Field(default="", max_length=80)
    waiting_duration_label: str = Field(default="", max_length=80)


class ConsultationCreateRequest(BaseModel):
    age_snapshot: str = Field(default="", max_length=20)
    gender_snapshot: str = Field(default="", max_length=10)
    special_population: str = Field(default="", max_length=20)
    chief_complaint: str = Field(default="", max_length=400)
    present_illness: str = Field(default="", max_length=2000)
    past_history: str = Field(default="", max_length=1000)
    allergy_history: str = Field(default="", max_length=1000)
    medication_history: str = Field(default="", max_length=1000)
    vital_signs: str = Field(default="", max_length=500)
    chronic_tags: list[str] = Field(default_factory=list)
    doctor_note: str = Field(default="", max_length=1000)
    visit_date: str = Field(default="", max_length=20)
    risk_level: str = Field(default="", max_length=100)
    detected_flags: list[str] = Field(default_factory=list)
    referral_suggestion: str = Field(default="", max_length=500)
    safety_note: str = Field(default="", max_length=1000)
    disclaimer: str = Field(
        default="仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。",
        max_length=200,
    )


class ConsultationReviewRequest(BaseModel):
    review_disposition: ConsultationReviewDisposition
    review_note: str = Field(default="", max_length=1000)

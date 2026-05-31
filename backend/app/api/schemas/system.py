from datetime import date
from typing import Any

from pydantic import BaseModel


class RootResponse(BaseModel):
    name: str
    status: str
    message: str


class HealthResponse(BaseModel):
    status: str


class SystemOverviewResponse(BaseModel):
    patient_count: int
    consultation_count: int
    pending_review_count: int
    reviewed_count: int
    high_risk_consultation_count: int
    active_knowledge_document_count: int


class DailyConsultationStat(BaseModel):
    date: str
    count: int


class RiskDistribution(BaseModel):
    high: int
    medium: int
    low: int


class ReviewThroughput(BaseModel):
    pending: int
    reviewed: int
    needs_followup: int


class TopChiefComplaint(BaseModel):
    complaint: str
    count: int


class RecentConsultationSummary(BaseModel):
    id: str
    patient_name: str
    chief_complaint: str
    risk_level: str
    created_at: str


class SystemAnalyticsResponse(BaseModel):
    daily_consultations: list[DailyConsultationStat]
    risk_distribution: RiskDistribution
    review_throughput: ReviewThroughput
    referral_rate: float
    top_chief_complaints: list[TopChiefComplaint]
    recent_consultations: list[RecentConsultationSummary]

from typing import Literal

from pydantic import BaseModel, Field

from app.api.schemas.rag import RagCitation, RagQueryRequest


class DiagnosticEvidenceContext(BaseModel):
    status: Literal["ok", "insufficient_evidence"]
    matched_topics: list[str] = Field(default_factory=list)
    citations: list[RagCitation] = Field(default_factory=list)
    safety_note: str = Field(default="")
    answer_model: str = Field(default="")
    used_model_fallback: bool = False


class DiagnosticCandidate(BaseModel):
    name: str
    reason: str
    source_refs: list[int] = Field(default_factory=list)


class ImmediateReferral(BaseModel):
    recommended: bool
    reason: str


class DiagnosticCardRequest(RagQueryRequest):
    evidence_context: DiagnosticEvidenceContext | None = None


class DiagnosticCardResponse(BaseModel):
    status: Literal["ok", "insufficient_evidence"]
    chief_complaint_summary: str
    symptoms_and_signs: list[str]
    risk_level: str
    suspected_conditions_top3: list[DiagnosticCandidate]
    recommended_checks: list[str]
    recommended_checks_refs: list[list[int]] = Field(default_factory=list)
    initial_disposition: list[str]
    initial_disposition_refs: list[list[int]] = Field(default_factory=list)
    immediate_referral: ImmediateReferral
    references: list[RagCitation]
    safety_note: str
    answer_model: str = Field(default="")
    used_model_fallback: bool = False
    disclaimer: str = Field(
        default="仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。",
    )

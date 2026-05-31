from pydantic import BaseModel, Field


class RiskReviewRequest(BaseModel):
    chief_complaint: str = Field(min_length=1, max_length=400)
    present_illness: str = Field(default="", max_length=2000)
    special_population: str = Field(default="", max_length=20)
    vital_signs: str = Field(default="", max_length=500)
    past_history: str = Field(default="", max_length=1000)
    allergy_history: str = Field(default="", max_length=500)
    medication_history: str = Field(default="", max_length=500)


class RiskRuleTrace(BaseModel):
    label: str
    category: str
    matched_text: str = Field(default="")
    effect: str
    weight: int = 0
    reason: str


class RiskVitalsSummary(BaseModel):
    parsed: bool = False
    spo2: float | None = None
    systolic_bp: int | None = None
    diastolic_bp: int | None = None
    heart_rate: int | None = None
    temperature: float | None = None
    abnormal_items: list[str] = Field(default_factory=list)
    triage_hint: str = Field(default="")
    severe_abnormality: bool = False
    moderate_abnormality: bool = False


class RiskReviewResponse(BaseModel):
    risk_level: str
    detected_flags: list[str]
    is_special_population: bool
    referral_suggestion: str
    safety_note: str
    risk_code: str = Field(default="unknown")
    risk_score: int = 0
    risk_summary: str = Field(default="")
    disposition_level: str = Field(default="routine")
    rule_traces: list[RiskRuleTrace] = Field(default_factory=list)
    vitals_summary: RiskVitalsSummary = Field(default_factory=RiskVitalsSummary)
    followup_priorities: list[str] = Field(default_factory=list)
    special_population_label: str = Field(default="")
    engine_version: str = Field(default="risk-engine-v2")
    disclaimer: str = Field(
        default="仅供辅助参考，不替代医生判断、正式诊断、处方与转诊决策。",
    )

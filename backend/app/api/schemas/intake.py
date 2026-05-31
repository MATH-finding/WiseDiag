"""症状追问相关的 API Schema"""
from pydantic import BaseModel, Field


class FollowUpCheckRequest(BaseModel):
    """检查是否需要追问的请求"""

    chief_complaint: str = Field(default="", max_length=400, description="主诉")
    present_illness: str = Field(default="", description="现病史")
    patient_context: str = Field(default="", description="患者背景")

    # OPQRST 字段
    onset: str = Field(default="", max_length=200, description="发病时间")
    provocation: str = Field(default="", max_length=200, description="诱发/加重因素")
    quality: str = Field(default="", max_length=200, description="症状性质")
    region: str = Field(default="", max_length=200, description="部位/放射")
    severity: str = Field(default="", max_length=100, description="严重程度")
    time: str = Field(default="", max_length=200, description="持续时间/频率")


class FollowUpCheckResponse(BaseModel):
    """追问检查响应"""

    need_followup: bool = Field(description="是否需要追问")
    completeness: float = Field(description="信息完整度 (0.0-1.0)")
    completeness_percentage: str = Field(description="完整度百分比")
    next_question: str | None = Field(default=None, description="下一个追问问题")
    missing_fields: list[dict] = Field(default_factory=list, description="缺失字段列表")
    collected_fields: list[dict] = Field(default_factory=list, description="已收集字段列表")


class DeepFollowUpRequest(BaseModel):
    """深度追问请求"""

    chief_complaint: str = Field(..., description="主诉")
    present_illness: str = Field(..., description="现病史")
    onset: str = Field(default="", description="发作时间")
    provocation: str = Field(default="", description="诱发/缓解因素")
    quality: str = Field(default="", description="性质")
    region: str = Field(default="", description="部位/放射")
    severity: str = Field(default="", description="严重程度")
    time: str = Field(default="", description="持续时间/频率")
    past_history: str = Field(default="", description="既往史")
    medication_history: str = Field(default="", description="用药史")


class DeepFollowUpQuestion(BaseModel):
    """深度追问问题"""

    question: str = Field(..., description="问题内容")
    reason: str = Field(..., description="追问原因")
    category: str = Field(..., description="问题类别")


class DeepFollowUpResponse(BaseModel):
    """深度追问响应"""

    questions: list[DeepFollowUpQuestion] = Field(..., description="追问问题列表")
    summary: str = Field(..., description="追问摘要")

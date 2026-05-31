"""
医疗 NER API schemas
"""
from pydantic import BaseModel, Field


class NERRequest(BaseModel):
    """NER 请求"""
    text: str = Field(..., description="待分析的临床文本")


class MedicalEntitySchema(BaseModel):
    """医疗实体"""
    text: str = Field(..., description="实体文本")
    type: str = Field(..., description="实体类型")
    confidence: float = Field(..., description="置信度 (0-1)")
    context: str = Field(..., description="上下文片段")


class NERResponse(BaseModel):
    """NER 响应"""
    entities: list[MedicalEntitySchema] = Field(..., description="识别到的实体列表")
    summary: str = Field(..., description="实体摘要")
    grouped: dict[str, list[MedicalEntitySchema]] = Field(..., description="按类型分组的实体")


class SmartParseRequest(BaseModel):
    """智能解析请求"""
    chief_complaint: str = Field(..., description="主诉")
    present_illness: str = Field(..., description="现病史")


class SmartParseResponse(BaseModel):
    """智能解析响应"""
    onset: str = Field(..., description="发作时间")
    provocation: str = Field(..., description="诱发/缓解因素")
    quality: str = Field(..., description="性质")
    region: str = Field(..., description="部位/放射")
    severity: str = Field(..., description="严重程度")
    time: str = Field(..., description="持续时间/频率")
    confidence: float = Field(..., description="整体置信度 (0-1)")
    summary: str = Field(..., description="解析摘要")

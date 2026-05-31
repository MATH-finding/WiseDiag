from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AuditLogRecord(BaseModel):
    id: str
    user_id: str
    user_name: str
    action: str
    target_type: str
    target_id: str
    detail: dict[str, Any] = Field(default_factory=dict)
    ip_address: str
    created_at: str


class AuditLogListResponse(BaseModel):
    logs: list[AuditLogRecord]
    total: int
    limit: int
    offset: int


class AuditActionInfo(BaseModel):
    code: str
    label: str


AUDIT_ACTION_LABELS: dict[str, str] = {
    "LOGIN": "登录系统",
    "LOGOUT": "退出登录",
    "PATIENT_CREATE": "新建患者档案",
    "PATIENT_UPDATE": "修改患者档案",
    "PATIENT_DELETE": "删除患者档案",
    "CONSULTATION_SUBMIT": "提交问诊记录",
    "CONSULTATION_REVIEW": "复核问诊记录",
    "KNOWLEDGE_IMPORT": "导入知识资料",
    "KNOWLEDGE_UPDATE": "更新知识资料",
    "KNOWLEDGE_DELETE": "删除知识资料",
    "KNOWLEDGE_PUBLISH": "上架/下架知识资料",
    "USER_CREATE": "新增医生账号",
    "USER_UPDATE": "更新医生账号",
    "USER_DELETE": "删除医生账号",
    "USER_DISABLE": "停用/启用医生账号",
    "PASSWORD_CHANGE": "修改密码",
    "PASSWORD_RESET": "找回密码",
    "EMAIL_CHANGE": "修改邮箱",
}

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps.auth import require_permission_dependency
from app.api.schemas.audit import AUDIT_ACTION_LABELS, AuditActionInfo, AuditLogListResponse, AuditLogRecord
from app.api.schemas.users import UserRecord
from app.db.session import get_db_session
from app.modules.auth.service import AuthenticatedUser
from app.modules.audit.service import count_audit_logs, list_audit_logs

router = APIRouter(prefix="/audit")
DbSession = Annotated[Session, Depends(get_db_session)]
AdminUser = Annotated[AuthenticatedUser, Depends(require_permission_dependency("users.manage"))]


def _map_log(log) -> AuditLogRecord:
    created_at = log.created_at.astimezone(timezone.utc).isoformat() if log.created_at else ""
    return AuditLogRecord(
        id=log.id,
        user_id=log.user_id,
        user_name=log.user_name,
        action=log.action,
        target_type=log.target_type,
        target_id=log.target_id,
        detail=log.detail or {},
        ip_address=log.ip_address,
        created_at=created_at,
    )


@router.get("/logs", response_model=AuditLogListResponse)
def read_audit_logs(
    db_session: DbSession,
    _: AdminUser,
    action: str | None = Query(default=None, description="按操作类型过滤，如 LOGIN, PATIENT_CREATE 等"),
    user_id: str | None = Query(default=None, description="按操作用户 ID 过滤"),
    date_from: str | None = Query(default=None, description="过滤起始日期，格式：YYYY-MM-DD"),
    date_to: str | None = Query(default=None, description="过滤截止日期，格式：YYYY-MM-DD"),
    limit: int = Query(20, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> AuditLogListResponse:
    parsed_date_from: datetime | None = None
    if date_from:
        parsed_date_from = datetime.strptime(date_from, "%Y-%m-%d").replace(tzinfo=timezone.utc)

    parsed_date_to: datetime | None = None
    if date_to:
        parsed_date_to = datetime.strptime(date_to, "%Y-%m-%d").replace(
            hour=23, minute=59, second=59, tzinfo=timezone.utc
        )

    logs = list_audit_logs(
        db_session,
        action=action,
        user_id=user_id,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
        limit=limit,
        offset=offset,
    )
    total = count_audit_logs(
        db_session,
        action=action,
        user_id=user_id,
        date_from=parsed_date_from,
        date_to=parsed_date_to,
    )
    return AuditLogListResponse(
        logs=[_map_log(log) for log in logs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/actions", response_model=list[AuditActionInfo])
def read_audit_action_types(_: AdminUser) -> list[AuditActionInfo]:
    return [
        AuditActionInfo(code=code, label=label)
        for code, label in AUDIT_ACTION_LABELS.items()
    ]

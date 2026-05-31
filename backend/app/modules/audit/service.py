from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.audit.models import AuditAction, AuditLogModel
from app.modules.audit.repository import AuditRepository


def record_audit_log(
    session: Session,
    *,
    action: AuditAction,
    user_id: str,
    user_name: str,
    target_type: str = "",
    target_id: str = "",
    detail: dict[str, Any] | None = None,
    ip_address: str = "",
) -> AuditLogModel:
    repository = AuditRepository(session)
    log = AuditLogModel(
        id=str(uuid4()),
        user_id=user_id,
        user_name=user_name,
        action=action.value,
        target_type=target_type,
        target_id=target_id,
        detail=detail or {},
        ip_address=ip_address,
    )
    return repository.add(log)


def list_audit_logs(
    session: Session,
    *,
    action: str | None = None,
    user_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[AuditLogModel]:
    repository = AuditRepository(session)
    return repository.list_logs(
        action=action,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )


def count_audit_logs(
    session: Session,
    *,
    action: str | None = None,
    user_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> int:
    repository = AuditRepository(session)
    return repository.count_logs(
        action=action,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
    )

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.modules.audit.models import AuditLogModel


class AuditRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, log: AuditLogModel) -> AuditLogModel:
        self._session.add(log)
        self._session.commit()
        return log

    def list_logs(
        self,
        *,
        action: str | None = None,
        user_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditLogModel]:
        query = self._session.query(AuditLogModel)

        if action:
            query = query.where(AuditLogModel.action == action)
        if user_id:
            query = query.where(AuditLogModel.user_id == user_id)
        if date_from:
            query = query.where(AuditLogModel.created_at >= date_from)
        if date_to:
            query = query.where(AuditLogModel.created_at <= date_to)

        return (
            query
            .order_by(desc(AuditLogModel.created_at))
            .offset(offset)
            .limit(limit)
            .all()
        )

    def count_logs(
        self,
        *,
        action: str | None = None,
        user_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> int:
        query = self._session.query(AuditLogModel)

        if action:
            query = query.where(AuditLogModel.action == action)
        if user_id:
            query = query.where(AuditLogModel.user_id == user_id)
        if date_from:
            query = query.where(AuditLogModel.created_at >= date_from)
        if date_to:
            query = query.where(AuditLogModel.created_at <= date_to)

        return query.count()

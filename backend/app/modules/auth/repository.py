from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db.base import Base


class RefreshTokenModel(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class PasswordResetCodeModel(Base):
    __tablename__ = "password_reset_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(String(40), nullable=False, default="password_reset", index=True)
    target_value: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class RefreshTokenRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, refresh_token: RefreshTokenModel) -> RefreshTokenModel:
        self._session.add(refresh_token)
        self._session.commit()
        self._session.refresh(refresh_token)
        return refresh_token

    def get_by_token_hash(self, token_hash: str) -> RefreshTokenModel | None:
        statement = select(RefreshTokenModel).where(RefreshTokenModel.token_hash == token_hash)
        return self._session.scalar(statement)

    def revoke(self, refresh_token: RefreshTokenModel, revoked_at: datetime) -> RefreshTokenModel:
        refresh_token.revoked_at = revoked_at
        self._session.add(refresh_token)
        self._session.commit()
        self._session.refresh(refresh_token)
        return refresh_token

    def revoke_by_user_id(self, user_id: str, revoked_at: datetime) -> None:
        statement = select(RefreshTokenModel).where(
            RefreshTokenModel.user_id == user_id,
            RefreshTokenModel.revoked_at.is_(None),
        )
        for refresh_token in self._session.scalars(statement).all():
            refresh_token.revoked_at = revoked_at
            self._session.add(refresh_token)
        self._session.commit()


class PasswordResetRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, reset_code: PasswordResetCodeModel) -> PasswordResetCodeModel:
        self._session.add(reset_code)
        self._session.commit()
        self._session.refresh(reset_code)
        return reset_code

    def get(self, request_id: str) -> PasswordResetCodeModel | None:
        return self._session.get(PasswordResetCodeModel, request_id)

    def revoke_active_codes_for_user(self, user_id: str, revoked_at: datetime, *, purpose: str | None = None) -> None:
        statement = select(PasswordResetCodeModel).where(
            PasswordResetCodeModel.user_id == user_id,
            PasswordResetCodeModel.consumed_at.is_(None),
        )
        if purpose is not None:
            statement = statement.where(PasswordResetCodeModel.purpose == purpose)
        for reset_code in self._session.scalars(statement).all():
            reset_code.consumed_at = revoked_at
            self._session.add(reset_code)
        self._session.commit()

    def consume(self, reset_code: PasswordResetCodeModel, consumed_at: datetime) -> PasswordResetCodeModel:
        reset_code.consumed_at = consumed_at
        self._session.add(reset_code)
        self._session.commit()
        self._session.refresh(reset_code)
        return reset_code

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.deps.rate_limit import limiter
from app.api.schemas.auth import (
    AuthLoginRequest,
    AuthLogoutRequest,
    AuthLogoutResponse,
    AuthMeResponse,
    AuthRefreshRequest,
    AuthTokenResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    MyEmailChangeConfirmRequest,
    MyEmailChangeConfirmResponse,
    MyEmailChangeRequest,
    MyEmailChangeRequestResponse,
    PasswordResetConfirmRequest,
    PasswordResetConfirmResponse,
    PasswordResetRequest,
    PasswordResetRequestResponse,
)
from app.db.session import get_db_session
from app.modules.audit.models import AuditAction
from app.modules.audit.service import record_audit_log
from app.modules.auth.repository import PasswordResetRepository
from app.modules.auth.security import hash_password, verify_password
from app.modules.auth.service import (
    AuthPermissionError,
    AuthValidationError,
    confirm_email_change,
    confirm_password_reset,
    get_authenticated_user,
    login,
    logout,
    refresh_access_token,
    request_email_change,
    request_password_reset,
)
from app.modules.users.service import get_user_model

router = APIRouter(prefix="/auth")
DbSession = Annotated[Session, Depends(get_db_session)]
bearer_scheme = HTTPBearer(auto_error=False)


@router.post("/login", response_model=AuthTokenResponse)
@limiter.limit("10/minute")
def login_user(request: Request, payload: AuthLoginRequest, db_session: DbSession) -> AuthTokenResponse:
    try:
        result = login(db_session, payload.identifier, payload.password)
        record_audit_log(
            db_session,
            action=AuditAction.LOGIN,
            user_id=result.user.id,
            user_name=result.user.display_name,
            ip_address=_get_client_ip(request),
        )
        return result
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/password/reset/request", response_model=PasswordResetRequestResponse)
@limiter.limit("5/minute")
def request_user_password_reset(
    request: Request,
    payload: PasswordResetRequest,
    db_session: DbSession,
) -> PasswordResetRequestResponse:
    _ = request
    try:
        return request_password_reset(db_session, payload.identifier)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/password/reset/confirm", response_model=PasswordResetConfirmResponse)
@limiter.limit("10/minute")
def confirm_user_password_reset(
    request: Request,
    payload: PasswordResetConfirmRequest,
    db_session: DbSession,
) -> PasswordResetConfirmResponse:
    try:
        reset_request = PasswordResetRepository(db_session).get(payload.request_id)
        target_user = get_user_model(db_session, reset_request.user_id) if reset_request is not None else None
        result = confirm_password_reset(
            db_session,
            request_id=payload.request_id,
            verification_code=payload.verification_code,
            new_password=payload.new_password,
        )
        record_audit_log(
            db_session,
            action=AuditAction.PASSWORD_RESET,
            user_id=target_user.id if target_user is not None else "",
            user_name=target_user.display_name if target_user is not None else "",
            target_type="user" if target_user is not None else "password_reset_request",
            target_id=target_user.id if target_user is not None else payload.request_id,
            detail={"request_id": payload.request_id},
            ip_address=_get_client_ip(request),
        )
        return result
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_user_token(payload: AuthRefreshRequest, db_session: DbSession) -> AuthTokenResponse:
    try:
        return refresh_access_token(db_session, payload.refresh_token)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/logout", response_model=AuthLogoutResponse)
def logout_user(payload: AuthLogoutRequest, db_session: DbSession) -> AuthLogoutResponse:
    logout(db_session, payload.refresh_token)
    return AuthLogoutResponse()


@router.get("/me", response_model=AuthMeResponse)
def read_me(
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthMeResponse:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")

    try:
        user = get_authenticated_user(db_session, credentials.credentials)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except AuthPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    return AuthMeResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        display_name=user.display_name,
        department=user.department,
        title=user.title,
        is_active=user.is_active,
        role_codes=user.role_codes,
        permission_codes=user.permission_codes,
        login_at=user.login_at,
    )


@router.post("/me/password", response_model=ChangePasswordResponse)
def change_my_password(
    request: Request,
    payload: ChangePasswordRequest,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> ChangePasswordResponse:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")

    try:
        auth_user = get_authenticated_user(db_session, credentials.credentials)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user_model = get_user_model(db_session, auth_user.id)
    if user_model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if not verify_password(payload.current_password, user_model.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="原密码输入错误")

    user_model.password_hash = hash_password(payload.new_password)
    db_session.add(user_model)
    db_session.commit()

    record_audit_log(
        db_session,
        action=AuditAction.PASSWORD_CHANGE,
        user_id=auth_user.id,
        user_name=auth_user.display_name,
        ip_address=_get_client_ip(request),
    )

    return ChangePasswordResponse()


@router.post("/me/email/request", response_model=MyEmailChangeRequestResponse)
@limiter.limit("5/minute")
def request_my_email_change(
    request: Request,
    payload: MyEmailChangeRequest,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> MyEmailChangeRequestResponse:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")
    try:
        auth_user = get_authenticated_user(db_session, credentials.credentials)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    try:
        return request_email_change(db_session, auth_user.id, payload.new_email)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/me/email/confirm", response_model=MyEmailChangeConfirmResponse)
def confirm_my_email_change(
    _request: Request,
    payload: MyEmailChangeConfirmRequest,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> MyEmailChangeConfirmResponse:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")
    try:
        auth_user = get_authenticated_user(db_session, credentials.credentials)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    try:
        result = confirm_email_change(
            db_session,
            user_id=auth_user.id,
            request_id=payload.request_id,
            verification_code=payload.verification_code,
        )
        record_audit_log(
            db_session,
            action=AuditAction.EMAIL_CHANGE,
            user_id=auth_user.id,
            user_name=auth_user.display_name,
            ip_address=_get_client_ip(_request),
        )
        return result
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""

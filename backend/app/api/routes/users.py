from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.schemas.users import RoleRecord, UserCreateRequest, UserPasswordUpdateRequest, UserRecord, UserUpdateRequest
from app.db.session import get_db_session
from app.modules.audit.models import AuditAction
from app.modules.audit.service import record_audit_log
from app.modules.auth.service import (
    AuthPermissionError,
    AuthValidationError,
    get_authenticated_user,
    require_permission,
)
from app.modules.users.service import (
    UserNotFoundError,
    UserValidationError,
    create_user,
    delete_user,
    get_user,
    list_roles,
    list_users,
    update_user,
    update_user_password,
)

router = APIRouter(prefix="/users")
DbSession = Annotated[Session, Depends(get_db_session)]
bearer_scheme = HTTPBearer(auto_error=False)


def _require_users_manage(
    db_session: Session,
    credentials: HTTPAuthorizationCredentials | None,
):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")
    try:
        user = get_authenticated_user(db_session, credentials.credentials)
        require_permission(user, "users.manage")
        return user
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except AuthPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc


def _get_client_ip(request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


@router.get("", response_model=list[UserRecord])
def read_users(
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> list[UserRecord]:
    _require_users_manage(db_session, credentials)
    return list_users(db_session)


@router.get("/roles", response_model=list[RoleRecord])
def read_roles(
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> list[RoleRecord]:
    _require_users_manage(db_session, credentials)
    return list_roles(db_session)


@router.get("/{user_id}", response_model=UserRecord)
def read_user(
    user_id: str,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> UserRecord:
    _require_users_manage(db_session, credentials)
    try:
        return get_user(db_session, user_id)
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("", response_model=UserRecord, status_code=status.HTTP_201_CREATED)
def create_user_record(
    payload: UserCreateRequest,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    request: Request,
) -> UserRecord:
    admin_user = _require_users_manage(db_session, credentials)
    try:
        result = create_user(db_session, payload)
        record_audit_log(
            db_session,
            action=AuditAction.USER_CREATE,
            user_id=admin_user.id,
            user_name=admin_user.display_name,
            target_type="user",
            target_id=result.id,
            detail={"username": result.username, "display_name": result.display_name},
            ip_address=_get_client_ip(request),
        )
        return result
    except UserValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/{user_id}", response_model=UserRecord)
def update_user_record(
    user_id: str,
    payload: UserUpdateRequest,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    request: Request,
) -> UserRecord:
    admin_user = _require_users_manage(db_session, credentials)
    try:
        result = update_user(db_session, user_id, payload)
        detail: dict = {"display_name": result.display_name}
        if payload.is_active is not None:
            detail["is_active"] = result.is_active
            if not result.is_active:
                record_audit_log(
                    db_session,
                    action=AuditAction.USER_DISABLE,
                    user_id=admin_user.id,
                    user_name=admin_user.display_name,
                    target_type="user",
                    target_id=result.id,
                    detail=detail,
                    ip_address=_get_client_ip(request),
                )
        if detail.get("is_active", True):
            record_audit_log(
                db_session,
                action=AuditAction.USER_UPDATE,
                user_id=admin_user.id,
                user_name=admin_user.display_name,
                target_type="user",
                target_id=result.id,
                detail=detail,
                ip_address=_get_client_ip(request),
            )
        return result
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except UserValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.patch("/{user_id}/password", response_model=UserRecord)
def update_user_password_record(
    user_id: str,
    payload: UserPasswordUpdateRequest,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    request: Request,
) -> UserRecord:
    admin_user = _require_users_manage(db_session, credentials)
    try:
        result = update_user_password(db_session, user_id, payload)
        record_audit_log(
            db_session,
            action=AuditAction.PASSWORD_CHANGE,
            user_id=admin_user.id,
            user_name=admin_user.display_name,
            target_type="user",
            target_id=result.id,
            ip_address=_get_client_ip(request),
        )
        return result
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_record(
    user_id: str,
    db_session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    request: Request,
) -> None:
    admin_user = _require_users_manage(db_session, credentials)
    try:
        delete_user(db_session, user_id)
        record_audit_log(
            db_session,
            action=AuditAction.USER_DELETE,
            user_id=admin_user.id,
            user_name=admin_user.display_name,
            target_type="user",
            target_id=user_id,
            ip_address=_get_client_ip(request),
        )
    except UserNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

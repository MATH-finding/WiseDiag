from typing import Annotated, Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import get_db_session
from app.modules.auth.service import AuthPermissionError, AuthenticatedUser, AuthValidationError, get_authenticated_user, require_permission

DbSession = Annotated[Session, Depends(get_db_session)]
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]


def get_current_user(db_session: DbSession, credentials: Credentials) -> AuthenticatedUser:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")

    try:
        return get_authenticated_user(db_session, credentials.credentials)
    except AuthValidationError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


def require_permission_dependency(permission_code: str) -> Callable[[AuthenticatedUser], AuthenticatedUser]:
    def dependency(current_user: Annotated[AuthenticatedUser, Depends(get_current_user)]) -> AuthenticatedUser:
        try:
            require_permission(current_user, permission_code)
            return current_user
        except AuthPermissionError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    return dependency

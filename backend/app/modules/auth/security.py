from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from uuid import uuid4

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from app.core.settings import settings

password_hasher = PasswordHash.recommended()


@dataclass(frozen=True)
class AuthPrincipal:
    user_id: str
    username: str
    role_codes: tuple[str, ...]
    permission_codes: tuple[str, ...]


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def build_access_token(*, user_id: str, username: str, role_codes: list[str], permission_codes: list[str]) -> tuple[str, datetime]:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_access_token_ttl_minutes)
    payload = {
        "sub": user_id,
        "username": username,
        "role_codes": role_codes,
        "permission_codes": permission_codes,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": int(expires_at.timestamp()),
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_at


def build_refresh_token(*, user_id: str) -> tuple[str, str, datetime, str]:
    raw_token = secrets.token_urlsafe(48)
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_token_ttl_days)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    return raw_token, token_hash, expires_at, str(uuid4())


def decode_access_token(token: str) -> AuthPrincipal:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
        )
    except InvalidTokenError as exc:
        raise ValueError("Invalid access token") from exc

    if payload.get("type") != "access":
        raise ValueError("Invalid access token")

    user_id = payload.get("sub")
    username = payload.get("username")
    role_codes = payload.get("role_codes", [])
    permission_codes = payload.get("permission_codes", [])

    if not isinstance(user_id, str) or not user_id:
        raise ValueError("Invalid access token")
    if not isinstance(username, str) or not username:
        raise ValueError("Invalid access token")

    return AuthPrincipal(
        user_id=user_id,
        username=username,
        role_codes=tuple(role for role in role_codes if isinstance(role, str)),
        permission_codes=tuple(permission for permission in permission_codes if isinstance(permission, str)),
    )


def hash_refresh_token(refresh_token: str) -> str:
    return hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()

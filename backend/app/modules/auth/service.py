from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
from uuid import uuid4

from sqlalchemy.orm import Session

from app.api.schemas.auth import (
    AuthTokenResponse,
    AuthUserProfile,
    MyEmailChangeConfirmResponse,
    MyEmailChangeRequestResponse,
    PasswordResetConfirmResponse,
    PasswordResetRequestResponse,
)
from app.modules.auth.mailer import EmailDeliveryError, send_verification_code_email
from app.modules.auth.repository import PasswordResetCodeModel, PasswordResetRepository, RefreshTokenModel, RefreshTokenRepository
from app.modules.auth.security import (
    build_access_token,
    build_refresh_token,
    hash_refresh_token,
    verify_password,
)
from app.modules.users.models import UserModel
from app.modules.users.service import (
    get_user_model,
    get_user_model_by_identifier,
    get_user_permission_codes,
    get_user_role_codes,
    normalize_optional_email,
    record_user_login,
    update_user_password_hash,
)

PASSWORD_RESET_TTL_MINUTES = 10
PASSWORD_RESET_CODE_LENGTH = 6

PURPOSE_PASSWORD_RESET = "password_reset"
PURPOSE_EMAIL_CHANGE = "email_change"


class AuthValidationError(Exception):
    pass


class AuthPermissionError(Exception):
    pass


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    username: str
    email: str
    display_name: str
    department: str
    title: str
    is_active: bool
    role_codes: list[str]
    permission_codes: list[str]
    login_at: str


def login(session: Session, identifier: str, password: str) -> AuthTokenResponse:
    user = get_user_model_by_identifier(session, identifier)
    if user is None or not verify_password(password, user.password_hash):
        raise AuthValidationError("账号、邮箱或密码错误")
    if not user.is_active:
        raise AuthValidationError("当前账号已停用")

    user = record_user_login(session, user)
    role_codes = get_user_role_codes(session, user.id)
    permission_codes = get_user_permission_codes(session, user.id)
    access_token, access_expires_at = build_access_token(
        user_id=user.id,
        username=user.username,
        role_codes=role_codes,
        permission_codes=permission_codes,
    )
    refresh_token, refresh_token_hash, refresh_expires_at, refresh_id = build_refresh_token(user_id=user.id)
    RefreshTokenRepository(session).add(
        RefreshTokenModel(
            id=refresh_id,
            user_id=user.id,
            token_hash=refresh_token_hash,
            expires_at=refresh_expires_at,
        )
    )

    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in_seconds=max(int((access_expires_at - datetime.now(timezone.utc)).total_seconds()), 0),
        user=_to_auth_user_profile(user, role_codes, permission_codes),
    )


def refresh_access_token(session: Session, refresh_token: str) -> AuthTokenResponse:
    refresh_token_hash = hash_refresh_token(refresh_token)
    repository = RefreshTokenRepository(session)
    stored_token = repository.get_by_token_hash(refresh_token_hash)
    if stored_token is None or stored_token.revoked_at is not None:
        raise AuthValidationError("Refresh token 无效")
    if stored_token.expires_at <= datetime.now(timezone.utc):
        raise AuthValidationError("Refresh token 已过期")

    user = get_user_model(session, stored_token.user_id)
    if user is None or not user.is_active:
        raise AuthValidationError("当前账号不可用")

    role_codes = get_user_role_codes(session, user.id)
    permission_codes = get_user_permission_codes(session, user.id)
    access_token, access_expires_at = build_access_token(
        user_id=user.id,
        username=user.username,
        role_codes=role_codes,
        permission_codes=permission_codes,
    )
    repository.revoke(stored_token, datetime.now(timezone.utc))
    next_refresh_token, next_refresh_token_hash, next_refresh_expires_at, next_refresh_id = build_refresh_token(user_id=user.id)
    repository.add(
        RefreshTokenModel(
            id=next_refresh_id,
            user_id=user.id,
            token_hash=next_refresh_token_hash,
            expires_at=next_refresh_expires_at,
        )
    )
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=next_refresh_token,
        expires_in_seconds=max(int((access_expires_at - datetime.now(timezone.utc)).total_seconds()), 0),
        user=_to_auth_user_profile(user, role_codes, permission_codes),
    )


def logout(session: Session, refresh_token: str) -> None:
    refresh_token_hash = hash_refresh_token(refresh_token)
    repository = RefreshTokenRepository(session)
    stored_token = repository.get_by_token_hash(refresh_token_hash)
    if stored_token is None or stored_token.revoked_at is not None:
        return
    repository.revoke(stored_token, datetime.now(timezone.utc))


def request_password_reset(session: Session, identifier: str) -> PasswordResetRequestResponse:
    raw = identifier.strip()
    if "@" not in raw:
        raise AuthValidationError("请输入账号绑定的QQ邮箱地址")

    from app.modules.users.service import normalize_optional_email
    normalized_email = normalize_optional_email(raw)
    if not normalized_email:
        raise AuthValidationError("邮箱格式不正确")

    user = get_user_model_by_identifier(session, raw)
    if user is None or not user.is_active:
        raise AuthValidationError("该邮箱未绑定任何账号，请确认后重试")

    if not user.email or user.email.lower() != normalized_email.lower():
        raise AuthValidationError("该邮箱未绑定任何账号，请确认后重试")

    masked_target = _mask_email(user.email)  # type: ignore[arg-type]
    repository = PasswordResetRepository(session)
    now = datetime.now(timezone.utc)
    repository.revoke_active_codes_for_user(user.id, now, purpose=PURPOSE_PASSWORD_RESET)

    verification_code = _generate_verification_code()
    reset_code = repository.add(
        PasswordResetCodeModel(
            id=str(uuid4()),
            user_id=user.id,
            purpose=PURPOSE_PASSWORD_RESET,
            target_value=user.email,
            code_hash=_hash_verification_code(verification_code),
            expires_at=now + timedelta(minutes=PASSWORD_RESET_TTL_MINUTES),
        )
    )

    try:
        send_verification_code_email(
            to_email=user.email,
            code=verification_code,
            subject_prefix="找回密码",
            purpose="找回登录密码",
        )
    except EmailDeliveryError as exc:
        raise AuthValidationError(str(exc)) from exc

    return PasswordResetRequestResponse(
        request_id=reset_code.id,
        channel="email",
        masked_target=masked_target,
    )


def confirm_password_reset(
    session: Session,
    *,
    request_id: str,
    verification_code: str,
    new_password: str,
) -> PasswordResetConfirmResponse:
    repository = PasswordResetRepository(session)
    reset_code = repository.get(request_id)
    if reset_code is None:
        raise AuthValidationError("找回密码请求不存在或已失效")
    if reset_code.consumed_at is not None:
        raise AuthValidationError("验证码已使用，请重新发起找回密码")
    if reset_code.expires_at <= datetime.now(timezone.utc):
        raise AuthValidationError("验证码已过期，请重新发起找回密码")
    if reset_code.code_hash != _hash_verification_code(verification_code):
        raise AuthValidationError("验证码错误")

    user = get_user_model(session, reset_code.user_id)
    if user is None or not user.is_active:
        raise AuthValidationError("当前账号不可用")

    update_user_password_hash(session, user, new_password)
    repository.consume(reset_code, datetime.now(timezone.utc))
    RefreshTokenRepository(session).revoke_by_user_id(user.id, datetime.now(timezone.utc))
    return PasswordResetConfirmResponse()


def get_authenticated_user(session: Session, access_token: str) -> AuthenticatedUser:
    from app.modules.auth.security import decode_access_token

    try:
        principal = decode_access_token(access_token)
    except ValueError as exc:
        raise AuthValidationError("Access token 无效") from exc

    user = get_user_model(session, principal.user_id)
    if user is None or not user.is_active:
        raise AuthValidationError("当前用户不存在或已停用")

    role_codes = get_user_role_codes(session, user.id)
    permission_codes = get_user_permission_codes(session, user.id)
    return AuthenticatedUser(
        id=user.id,
        username=user.username,
        email=user.email or "",
        display_name=user.display_name,
        department=user.department,
        title=user.title,
        is_active=user.is_active,
        role_codes=role_codes,
        permission_codes=permission_codes,
        login_at=user.last_login_at.astimezone(timezone.utc).isoformat() if user.last_login_at else "",
    )


def require_permission(user: AuthenticatedUser, permission_code: str) -> None:
    if permission_code not in user.permission_codes:
        raise AuthPermissionError("权限不足")


def require_role(user: AuthenticatedUser, role_code: str) -> None:
    if role_code not in user.role_codes:
        raise AuthPermissionError("权限不足")


def _to_auth_user_profile(user: UserModel, role_codes: list[str], permission_codes: list[str]) -> AuthUserProfile:
    return AuthUserProfile(
        id=user.id,
        username=user.username,
        email=user.email or "",
        display_name=user.display_name,
        department=user.department,
        title=user.title,
        is_active=user.is_active,
        role_codes=role_codes,
        permission_codes=permission_codes,
    )


def _generate_verification_code() -> str:
    seed = uuid4().hex
    digits = ''.join(char for char in seed if char.isdigit())
    if len(digits) < PASSWORD_RESET_CODE_LENGTH:
        digits = f"{digits}{hashlib.sha256(seed.encode('utf-8')).hexdigest()}"
    return digits[:PASSWORD_RESET_CODE_LENGTH]


def _hash_verification_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def _mask_email(email: str) -> str:
    local_part, _, domain = email.partition('@')
    if not domain:
        return email
    if len(local_part) <= 2:
        masked_local = f"{local_part[:1]}*"
    else:
        masked_local = f"{local_part[:2]}***"
    return f"{masked_local}@{domain}"


def request_email_change(session: Session, user_id: str, new_email: str) -> MyEmailChangeRequestResponse:
    from app.modules.users.repository import UserRepository
    normalized = normalize_optional_email(new_email)
    if not normalized:
        raise AuthValidationError("邮箱格式无效")

    user = get_user_model(session, user_id)
    if user is None or not user.is_active:
        raise AuthValidationError("当前账号不可用")

    if user.email and user.email == normalized:
        raise AuthValidationError("新邮箱与当前邮箱相同")

    existing = UserRepository(session).get_by_identifier(normalized)
    if existing is not None and existing.id != user_id:
        raise AuthValidationError("该邮箱已被其他账号使用")

    repository = PasswordResetRepository(session)
    now = datetime.now(timezone.utc)
    repository.revoke_active_codes_for_user(user_id, now, purpose=PURPOSE_EMAIL_CHANGE)

    verification_code = _generate_verification_code()
    reset_code = repository.add(
        PasswordResetCodeModel(
            id=str(uuid4()),
            user_id=user_id,
            purpose=PURPOSE_EMAIL_CHANGE,
            target_value=normalized,
            code_hash=_hash_verification_code(verification_code),
            expires_at=now + timedelta(minutes=PASSWORD_RESET_TTL_MINUTES),
        )
    )

    try:
        send_verification_code_email(
            to_email=normalized,
            code=verification_code,
            subject_prefix="修改邮箱",
            purpose="修改账号邮箱",
        )
    except EmailDeliveryError as exc:
        raise AuthValidationError(str(exc)) from exc

    return MyEmailChangeRequestResponse(
        request_id=reset_code.id,
        masked_target=_mask_email(normalized),
    )


def confirm_email_change(session: Session, user_id: str, request_id: str, verification_code: str) -> MyEmailChangeConfirmResponse:
    from app.modules.users.repository import UserRepository
    repository = PasswordResetRepository(session)
    reset_code = repository.get(request_id)
    if reset_code is None or reset_code.user_id != user_id or reset_code.purpose != PURPOSE_EMAIL_CHANGE:
        raise AuthValidationError("邮箱修改请求不存在或已失效")
    if reset_code.consumed_at is not None:
        raise AuthValidationError("验证码已使用，请重新发起修改邮箱")
    if reset_code.expires_at <= datetime.now(timezone.utc):
        raise AuthValidationError("验证码已过期，请重新发起修改邮箱")
    if reset_code.code_hash != _hash_verification_code(verification_code):
        raise AuthValidationError("验证码错误")

    new_email = reset_code.target_value
    existing = UserRepository(session).get_by_identifier(new_email)
    if existing is not None and existing.id != user_id:
        raise AuthValidationError("该邮箱已被其他账号使用，请重新发起修改邮箱")

    user = get_user_model(session, user_id)
    if user is None or not user.is_active:
        raise AuthValidationError("当前账号不可用")

    user.email = new_email
    session.add(user)
    repository.consume(reset_code, datetime.now(timezone.utc))
    RefreshTokenRepository(session).revoke_by_user_id(user_id, datetime.now(timezone.utc))
    session.commit()
    return MyEmailChangeConfirmResponse()

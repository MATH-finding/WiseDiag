from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.api.schemas.users import RoleRecord, UserCreateRequest, UserPasswordUpdateRequest, UserRecord, UserUpdateRequest
from app.core.settings import settings
from app.modules.auth.security import hash_password
from app.modules.users.models import PermissionModel, RoleModel, UserModel
from app.modules.users.repository import PermissionRepository, RolePermissionRepository, RoleRepository, UserRepository, UserRoleRepository

ROLE_DEFINITIONS = {
    "doctor": {
        "name": "医生",
        "description": "可访问患者、问诊、审核与 RAG 能力。",
        "permissions": [
            "patients.read",
            "patients.write",
            "consultations.read",
            "consultations.review",
            "rag.use",
            "rag.library.read",
        ],
    },
    "admin": {
        "name": "管理员",
        "description": "负责平台账号、角色、资料库与系统管理。",
        "permissions": [
            "users.manage",
            "roles.manage",
            "rag.library.read",
            "rag.library.manage",
        ],
    },
}

PERMISSION_DEFINITIONS = {
    "patients.read": "查看患者档案",
    "patients.write": "编辑患者档案",
    "consultations.read": "查看问诊记录",
    "consultations.review": "提交医生复核",
    "rag.use": "使用 RAG 与诊断卡片能力",
    "rag.library.read": "查看资料库",
    "rag.library.manage": "维护资料库",
    "users.manage": "管理平台用户",
    "roles.manage": "管理角色权限",
}


class UserNotFoundError(Exception):
    pass


class UserValidationError(Exception):
    pass


def seed_auth_defaults(session: Session) -> None:
    permission_repository = PermissionRepository(session)
    role_repository = RoleRepository(session)
    role_permission_repository = RolePermissionRepository(session)
    user_repository = UserRepository(session)
    user_role_repository = UserRoleRepository(session)

    permission_ids_by_code: dict[str, str] = {}
    for code, description in PERMISSION_DEFINITIONS.items():
        permission = permission_repository.get_by_code(code)
        if permission is None:
            permission = permission_repository.add(
                PermissionModel(
                    id=str(uuid4()),
                    code=code,
                    name=code,
                    description=description,
                )
            )
        permission_ids_by_code[code] = permission.id

    role_ids_by_code: dict[str, str] = {}
    for code, definition in ROLE_DEFINITIONS.items():
        role = role_repository.get_by_code(code)
        if role is None:
            role = role_repository.add(
                RoleModel(
                    id=str(uuid4()),
                    code=code,
                    name=definition["name"],
                    description=definition["description"],
                )
            )
        role_ids_by_code[code] = role.id

    for role_code, definition in ROLE_DEFINITIONS.items():
        role_id = role_ids_by_code[role_code]
        permission_ids = [permission_ids_by_code[permission_code] for permission_code in definition["permissions"]]
        role_permission_repository.replace_permission_ids_for_role(role_id, permission_ids)

    session.commit()

    doctor_role_id = role_ids_by_code.get("doctor")
    if doctor_role_id:
        for doc_data in [
            ("DR-001", "zhangmh", "zhangmh@huizhen.ai", "13800000001", "张明华", "全科", "主治医师"),
            ("DR-002", "liminhua", "liminhua@huizhen.ai", "13800000002", "李敏华", "内科", "副主任医师"),
        ]:
            doc_id, username, email, phone, display_name, department, title = doc_data
            normalized_username = normalize_username(username)
            normalized_email = normalize_optional_email(email)
            normalized_phone = normalize_optional_phone(phone)
            existing = user_repository.get_by_username(normalized_username)
            if existing is None:
                doctor = user_repository.add(
                    UserModel(
                        id=doc_id,
                        username=normalized_username,
                        email=normalized_email,
                        phone=normalized_phone,
                        password_hash=hash_password("doctor123"),
                        display_name=display_name,
                        department=department,
                        title=title,
                        is_active=True,
                    )
                )
                user_role_repository.replace_roles_for_user(doctor.id, [doctor_role_id])
            else:
                updated = False
                if existing.email != normalized_email:
                    existing.email = normalized_email
                    updated = True
                if existing.phone != normalized_phone:
                    existing.phone = normalized_phone
                    updated = True
                if updated:
                    user_repository.save(existing)

    normalized_admin_username = normalize_username(settings.auth_bootstrap_admin_username)
    normalized_admin_email = normalize_optional_email("admin@huizhen.ai")
    normalized_admin_phone = normalize_optional_phone("13800000000")
    admin_user = user_repository.get_by_username(normalized_admin_username)
    if admin_user is None:
        admin_user = user_repository.add(
            UserModel(
                id=str(uuid4()),
                username=normalized_admin_username,
                email=normalized_admin_email,
                phone=normalized_admin_phone,
                password_hash=hash_password(settings.auth_bootstrap_admin_password),
                display_name=settings.auth_bootstrap_admin_display_name,
                department=settings.auth_bootstrap_admin_department,
                title=settings.auth_bootstrap_admin_title,
                is_active=True,
            )
        )
        user_role_repository.replace_roles_for_user(admin_user.id, [role_ids_by_code["admin"]])
    else:
        updated = False
        if admin_user.email != normalized_admin_email:
            admin_user.email = normalized_admin_email
            updated = True
        if admin_user.phone != normalized_admin_phone:
            admin_user.phone = normalized_admin_phone
            updated = True
        if updated:
            user_repository.save(admin_user)


def list_users(session: Session) -> list[UserRecord]:
    repository = UserRepository(session)
    return [_to_user_record(session, user) for user in repository.list()]


def list_roles(session: Session) -> list[RoleRecord]:
    role_repository = RoleRepository(session)
    role_permission_repository = RolePermissionRepository(session)
    roles = role_repository.list()
    return [
        RoleRecord(
            code=role.code,
            name=role.name,
            description=role.description,
            permission_codes=role_permission_repository.list_permission_codes_by_role_ids([role.id]),
        )
        for role in roles
    ]


def get_user(session: Session, user_id: str) -> UserRecord:
    repository = UserRepository(session)
    user = repository.get(user_id)
    if user is None:
        raise UserNotFoundError(f"User {user_id} not found")
    return _to_user_record(session, user)


def create_user(session: Session, payload: UserCreateRequest) -> UserRecord:
    user_repository = UserRepository(session)
    role_repository = RoleRepository(session)
    user_role_repository = UserRoleRepository(session)

    normalized_username = normalize_username(payload.username)
    normalized_email = normalize_optional_email(payload.email)
    normalized_phone = normalize_optional_phone(payload.phone)
    _ensure_identifiers_available(
        user_repository,
        username=normalized_username,
        email=normalized_email,
        phone=normalized_phone,
    )

    role_ids = _resolve_role_ids(role_repository, payload.role_codes or ["doctor"])
    user = user_repository.add(
        UserModel(
            id=str(uuid4()),
            username=normalized_username,
            email=normalized_email,
            phone=normalized_phone,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name.strip(),
            department=payload.department.strip(),
            title=payload.title.strip(),
            is_active=payload.is_active,
        )
    )
    user_role_repository.replace_roles_for_user(user.id, role_ids)
    return _to_user_record(session, user)


def update_user(session: Session, user_id: str, payload: UserUpdateRequest) -> UserRecord:
    user_repository = UserRepository(session)
    role_repository = RoleRepository(session)
    user_role_repository = UserRoleRepository(session)

    user = user_repository.get(user_id)
    if user is None:
        raise UserNotFoundError(f"User {user_id} not found")

    if payload.email is not None:
        user.email = _ensure_identifier_available(
            user_repository,
            identifier=normalize_optional_email(payload.email),
            exclude_user_id=user.id,
            label="邮箱",
        )
    if payload.phone is not None:
        user.phone = _ensure_identifier_available(
            user_repository,
            identifier=normalize_optional_phone(payload.phone),
            exclude_user_id=user.id,
            label="手机号",
        )
    if payload.display_name is not None:
        user.display_name = payload.display_name.strip()
    if payload.department is not None:
        user.department = payload.department.strip()
    if payload.title is not None:
        user.title = payload.title.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active
    user_repository.save(user)

    if payload.role_codes is not None:
        role_ids = _resolve_role_ids(role_repository, payload.role_codes)
        user_role_repository.replace_roles_for_user(user.id, role_ids)

    return _to_user_record(session, user)


def update_user_password(session: Session, user_id: str, payload: UserPasswordUpdateRequest) -> UserRecord:
    user_repository = UserRepository(session)
    user = user_repository.get(user_id)
    if user is None:
        raise UserNotFoundError(f"User {user_id} not found")

    user.password_hash = hash_password(payload.password)
    user_repository.save(user)
    return _to_user_record(session, user)


def update_user_password_hash(session: Session, user: UserModel, password: str) -> UserModel:
    repository = UserRepository(session)
    user.password_hash = hash_password(password)
    return repository.save(user)


def delete_user(session: Session, user_id: str) -> None:
    user_repository = UserRepository(session)
    user = user_repository.get(user_id)
    if user is None:
        raise UserNotFoundError(f"User {user_id} not found")
    user_repository.delete(user)


def record_user_login(session: Session, user: UserModel) -> UserModel:
    repository = UserRepository(session)
    user.last_login_at = datetime.now(timezone.utc)
    return repository.save(user)


def get_user_permission_codes(session: Session, user_id: str) -> list[str]:
    user_repository = UserRepository(session)
    role_repository = RoleRepository(session)
    user_role_repository = UserRoleRepository(session)
    role_permission_repository = RolePermissionRepository(session)

    user = user_repository.get(user_id)
    if user is None:
        return []
    role_codes = user_role_repository.list_role_codes_by_user_id(user_id)
    role_ids = [role.id for role in role_repository.list() if role.code in role_codes]
    return role_permission_repository.list_permission_codes_by_role_ids(role_ids)


def get_user_role_codes(session: Session, user_id: str) -> list[str]:
    return UserRoleRepository(session).list_role_codes_by_user_id(user_id)


def get_user_model_by_username(session: Session, username: str) -> UserModel | None:
    return UserRepository(session).get_by_username(normalize_username(username))


def get_user_model_by_identifier(session: Session, identifier: str) -> UserModel | None:
    repository = UserRepository(session)
    raw_identifier = identifier.strip()
    if not raw_identifier:
        return None
    if "@" in raw_identifier:
        return repository.get_by_email(normalize_optional_email(raw_identifier) or "")
    if _looks_like_phone_identifier(raw_identifier):
        return repository.get_by_phone(normalize_optional_phone(raw_identifier) or "")
    return repository.get_by_username(normalize_username(raw_identifier))


def get_user_model(session: Session, user_id: str) -> UserModel | None:
    return UserRepository(session).get(user_id)


def normalize_username(value: str) -> str:
    return value.strip().lower()


def normalize_optional_email(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    return normalized or None


def normalize_optional_phone(value: str | None) -> str | None:
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    if raw.startswith("+"):
        digits = "".join(char for char in raw if char.isdigit())
        return f"+{digits}" if digits else None
    digits = "".join(char for char in raw if char.isdigit())
    return digits or None


def _looks_like_phone_identifier(value: str) -> bool:
    allowed_chars = {"+", "-", "(", ")", " "}
    return bool(value) and all(char.isdigit() or char in allowed_chars for char in value)


def _resolve_role_ids(role_repository: RoleRepository, role_codes: list[str]) -> list[str]:
    normalized_codes = [code.strip() for code in role_codes if code.strip()]
    if not normalized_codes:
        raise UserValidationError("At least one role is required")

    role_ids: list[str] = []
    for code in normalized_codes:
        role = role_repository.get_by_code(code)
        if role is None:
            raise UserValidationError(f"Unknown role: {code}")
        role_ids.append(role.id)
    return role_ids


def _ensure_identifiers_available(
    repository: UserRepository,
    *,
    username: str,
    email: str | None,
    phone: str | None,
) -> None:
    _ensure_identifier_available(repository, identifier=username, label="用户名")
    _ensure_identifier_available(repository, identifier=email, label="邮箱")
    _ensure_identifier_available(repository, identifier=phone, label="手机号")


def _ensure_identifier_available(
    repository: UserRepository,
    *,
    identifier: str | None,
    label: str,
    exclude_user_id: str | None = None,
) -> str | None:
    if identifier is None:
        return None
    existing = repository.get_by_identifier(identifier)
    if existing is not None and existing.id != exclude_user_id:
        raise UserValidationError(f"{label}已存在")
    return identifier


def _to_user_record(session: Session, user: UserModel) -> UserRecord:
    role_codes = get_user_role_codes(session, user.id)
    created_at = user.created_at.astimezone(timezone.utc).isoformat() if user.created_at else ""
    updated_at = user.updated_at.astimezone(timezone.utc).isoformat() if user.updated_at else ""
    last_login_at = user.last_login_at.astimezone(timezone.utc).isoformat() if user.last_login_at else ""
    return UserRecord(
        id=user.id,
        username=user.username,
        email=user.email or "",
        phone=user.phone or "",
        display_name=user.display_name,
        department=user.department,
        title=user.title,
        is_active=user.is_active,
        role_codes=role_codes,
        created_at=created_at,
        updated_at=updated_at,
        last_login_at=last_login_at,
    )

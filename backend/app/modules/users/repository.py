from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.users.models import PermissionModel, RoleModel, RolePermissionModel, UserModel, UserRoleModel


class UserRepository:
    def __init__(self, session: Session):
        self._session = session

    def count(self) -> int:
        return len(list(self._session.scalars(select(UserModel.id)).all()))

    def list(self) -> list[UserModel]:
        statement = select(UserModel).order_by(UserModel.created_at.desc(), UserModel.id.desc())
        return list(self._session.scalars(statement).all())

    def get(self, user_id: str) -> UserModel | None:
        return self._session.get(UserModel, user_id)

    def get_by_username(self, username: str) -> UserModel | None:
        statement = select(UserModel).where(UserModel.username == username)
        return self._session.scalar(statement)

    def get_by_email(self, email: str) -> UserModel | None:
        statement = select(UserModel).where(UserModel.email == email)
        return self._session.scalar(statement)

    def get_by_phone(self, phone: str) -> UserModel | None:
        statement = select(UserModel).where(UserModel.phone == phone)
        return self._session.scalar(statement)

    def get_by_identifier(self, identifier: str) -> UserModel | None:
        statement = select(UserModel).where(
            or_(
                UserModel.username == identifier,
                UserModel.email == identifier,
                UserModel.phone == identifier,
            )
        )
        return self._session.scalar(statement)

    def add(self, user: UserModel) -> UserModel:
        self._session.add(user)
        self._session.commit()
        self._session.refresh(user)
        return user

    def save(self, user: UserModel) -> UserModel:
        self._session.add(user)
        self._session.commit()
        self._session.refresh(user)
        return user

    def delete(self, user: UserModel) -> None:
        self._session.delete(user)
        self._session.commit()


class RoleRepository:
    def __init__(self, session: Session):
        self._session = session

    def list(self) -> list[RoleModel]:
        statement = select(RoleModel).order_by(RoleModel.code.asc())
        return list(self._session.scalars(statement).all())

    def get_by_code(self, code: str) -> RoleModel | None:
        statement = select(RoleModel).where(RoleModel.code == code)
        return self._session.scalar(statement)

    def add(self, role: RoleModel) -> RoleModel:
        self._session.add(role)
        self._session.flush()
        return role


class PermissionRepository:
    def __init__(self, session: Session):
        self._session = session

    def list(self) -> list[PermissionModel]:
        statement = select(PermissionModel).order_by(PermissionModel.code.asc())
        return list(self._session.scalars(statement).all())

    def get_by_code(self, code: str) -> PermissionModel | None:
        statement = select(PermissionModel).where(PermissionModel.code == code)
        return self._session.scalar(statement)

    def add(self, permission: PermissionModel) -> PermissionModel:
        self._session.add(permission)
        self._session.flush()
        return permission


class UserRoleRepository:
    def __init__(self, session: Session):
        self._session = session

    def list_role_codes_by_user_id(self, user_id: str) -> list[str]:
        statement = (
            select(RoleModel.code)
            .join(UserRoleModel, UserRoleModel.role_id == RoleModel.id)
            .where(UserRoleModel.user_id == user_id)
            .order_by(RoleModel.code.asc())
        )
        return list(self._session.scalars(statement).all())

    def replace_roles_for_user(self, user_id: str, role_ids: list[str]) -> None:
        statement = select(UserRoleModel).where(UserRoleModel.user_id == user_id)
        for row in self._session.scalars(statement).all():
            self._session.delete(row)
        for role_id in role_ids:
            self._session.add(UserRoleModel(user_id=user_id, role_id=role_id))
        self._session.commit()


class RolePermissionRepository:
    def __init__(self, session: Session):
        self._session = session

    def list_permission_codes_by_role_ids(self, role_ids: list[str]) -> list[str]:
        if not role_ids:
            return []
        statement = (
            select(PermissionModel.code)
            .join(RolePermissionModel, RolePermissionModel.permission_id == PermissionModel.id)
            .where(RolePermissionModel.role_id.in_(role_ids))
            .order_by(PermissionModel.code.asc())
        )
        return list(dict.fromkeys(self._session.scalars(statement).all()))

    def replace_permission_ids_for_role(self, role_id: str, permission_ids: list[str]) -> None:
        statement = select(RolePermissionModel).where(RolePermissionModel.role_id == role_id)
        for row in self._session.scalars(statement).all():
            self._session.delete(row)
        for permission_id in permission_ids:
            self._session.add(RolePermissionModel(role_id=role_id, permission_id=permission_id))
        self._session.flush()

    def add_mapping(self, role_id: str, permission_id: str) -> None:
        self._session.add(RolePermissionModel(role_id=role_id, permission_id=permission_id))
        self._session.flush()

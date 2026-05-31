from __future__ import annotations

from pydantic import BaseModel, Field


class RoleRecord(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    permission_codes: list[str] = Field(default_factory=list)


class UserRecord(BaseModel):
    id: str
    username: str = Field(min_length=1, max_length=64)
    email: str = Field(default="", max_length=120)
    phone: str = Field(default="", max_length=32)
    display_name: str = Field(min_length=1, max_length=80)
    department: str = Field(default="", max_length=80)
    title: str = Field(default="", max_length=80)
    is_active: bool = True
    role_codes: list[str] = Field(default_factory=list)
    created_at: str = Field(default="")
    updated_at: str = Field(default="")
    last_login_at: str = Field(default="")


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    email: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    department: str = Field(default="", max_length=80)
    title: str = Field(default="", max_length=80)
    role_codes: list[str] = Field(default_factory=list)
    is_active: bool = True


class UserUpdateRequest(BaseModel):
    email: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    department: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, max_length=80)
    role_codes: list[str] | None = None
    is_active: bool | None = None


class UserPasswordUpdateRequest(BaseModel):
    password: str = Field(min_length=6, max_length=128)

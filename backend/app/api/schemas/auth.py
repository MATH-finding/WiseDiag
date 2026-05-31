from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class AuthUserProfile(BaseModel):
    id: str
    username: str = Field(min_length=1, max_length=64)
    email: str = Field(default="")
    display_name: str = Field(min_length=1, max_length=80)
    department: str = Field(default="", max_length=80)
    title: str = Field(default="", max_length=80)
    is_active: bool = True
    role_codes: list[str] = Field(default_factory=list)
    permission_codes: list[str] = Field(default_factory=list)


class AuthLoginRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=128)


class AuthRefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=512)


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: AuthUserProfile


class AuthMeResponse(AuthUserProfile):
    login_at: str = Field(default="")


class AuthLogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=512)


class AuthLogoutResponse(BaseModel):
    success: bool = True
    message: str = "已退出登录。"


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class ChangePasswordResponse(BaseModel):
    success: bool = True
    message: str = "密码已更新。"


class PasswordResetRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=120)


class PasswordResetRequestResponse(BaseModel):
    success: bool = True
    message: str = "验证码已发送至邮箱，请查收。"
    request_id: str = Field(default="")
    channel: str = Field(default="")
    masked_target: str = Field(default="")


class PasswordResetConfirmRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=36)
    verification_code: str = Field(min_length=4, max_length=12)
    new_password: str = Field(min_length=6, max_length=128)


class PasswordResetConfirmResponse(BaseModel):
    success: bool = True
    message: str = "密码已重置，请使用新密码登录。"


class MyEmailChangeRequest(BaseModel):
    new_email: str = Field(min_length=3, max_length=120)


class MyEmailChangeRequestResponse(BaseModel):
    success: bool = True
    message: str = "验证码已发送至新邮箱，请查收。"
    request_id: str = Field(default="")
    masked_target: str = Field(default="")


class MyEmailChangeConfirmRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=36)
    verification_code: str = Field(min_length=4, max_length=12)


class MyEmailChangeConfirmResponse(BaseModel):
    success: bool = True
    message: str = "邮箱已更新，请重新登录。"

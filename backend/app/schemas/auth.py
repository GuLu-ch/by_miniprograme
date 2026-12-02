"""
auth.py —— 认证与用户相关 Schema
"""

from datetime import datetime

from pydantic import Field

from app.schemas.common import CamelModel


class WxLoginIn(CamelModel):
    """微信登录入参"""

    code: str = Field(min_length=1, max_length=128, description='wx.login 获取的 code')
    phone: str = Field(pattern=r'^1[3-9]\d{9}$', description='后台登记的手机号')


class AdminLoginIn(CamelModel):
    """后台账号密码登录入参"""

    account: str = Field(min_length=1, max_length=20, description='手机号')
    password: str = Field(min_length=1, max_length=64, description='密码')


class PasswordIn(CamelModel):
    """修改密码入参"""

    old_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=32)


class DepartmentOut(CamelModel):
    """部门输出"""

    id: int
    name: str


class UserOut(CamelModel):
    """用户输出"""

    id: int
    name: str
    phone: str
    role: str
    gender: str | None = None
    avatar_url: str = ''
    departments: list[DepartmentOut] = Field(default_factory=list)


class LoginOut(CamelModel):
    """登录响应"""

    token: str
    user: UserOut
    is_first_login: bool


class ProfileIn(CamelModel):
    """首次登录完善信息入参"""

    gender: str = Field(pattern='^(male|female)$')
    avatar_url: str | None = Field(default=None, max_length=500)


class AvatarIn(CamelModel):
    """单独修改头像，不影响性别等资料"""

    avatar_url: str = Field(min_length=1, max_length=500)


class TasteIn(CamelModel):
    """口味偏好入参"""

    preference: list[str] = Field(default_factory=list)
    taboo: list[str] = Field(default_factory=list)


class TasteOut(CamelModel):
    """口味偏好输出"""

    preference: list[str] = Field(default_factory=list)
    taboo: list[str] = Field(default_factory=list)


# ===== 后台用户管理 =====

class UserCreateIn(CamelModel):
    """新增用户（后台预先创建员工）"""

    name: str = Field(min_length=1, max_length=50)
    phone: str = Field(pattern=r'^1[3-9]\d{9}$')
    role: str = Field(default='staff', pattern='^(admin|staff|chef)$')
    gender: str | None = Field(default=None, pattern='^(male|female)$')
    avatar_url: str | None = Field(default=None, max_length=500)
    password: str | None = Field(default=None, min_length=6, max_length=32)
    department_ids: list[int] = Field(default_factory=list)


class UserUpdateIn(CamelModel):
    """修改用户"""

    name: str = Field(min_length=1, max_length=50)
    phone: str = Field(pattern=r'^1[3-9]\d{9}$')
    role: str = Field(pattern='^(admin|staff|chef)$')
    gender: str | None = Field(default=None, pattern='^(male|female)$')
    avatar_url: str | None = Field(default=None, max_length=500)
    department_ids: list[int] = Field(default_factory=list)


class UserAdminOut(CamelModel):
    """后台用户列表项"""

    id: int
    name: str
    phone: str
    role: str
    gender: str | None = None
    avatar_url: str = ''
    is_active: bool = True
    openid_bound: bool = False
    departments: list[DepartmentOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class PasswordResetIn(CamelModel):
    """重置密码"""

    password: str = Field(min_length=6, max_length=32)


class UserStatusIn(CamelModel):
    """启用 / 停用"""

    is_active: bool

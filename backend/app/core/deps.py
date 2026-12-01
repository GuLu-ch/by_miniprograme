"""
deps.py —— FastAPI 依赖
当前用户解析与角色校验。
"""

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import forbidden, unauthorized
from app.core.security import decode_token_details
from app.models.user import User


def get_current_user(
    authorization: str | None = Header(default=None, description='Bearer <token>'),
    db: Session = Depends(get_db),
) -> User:
    """从 Authorization 头解析当前登录用户"""
    if not authorization or not authorization.startswith('Bearer '):
        raise unauthorized()

    details = decode_token_details(authorization[7:].strip())
    if details is None:
        raise unauthorized()
    user_id, token_version = details

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise unauthorized()
    # 改密、重置密码或解绑微信后版本号递增，旧 token 立即失效
    if int(user.token_version or 0) != token_version:
        raise unauthorized()
    return user


def require_roles(*roles: str):
    """角色校验依赖：require_roles('admin', 'chef')"""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise forbidden('无权限访问')
        return user

    return checker

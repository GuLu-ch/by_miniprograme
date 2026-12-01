"""
api/auth.py —— 认证接口
对应 doc/API接口文档.md 第 1 节。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.response import ok
from app.models.user import User
from app.schemas.auth import AdminLoginIn, PasswordIn, WxLoginIn
from app.schemas.common import dump
from app.services import auth_service

router = APIRouter(prefix='/auth', tags=['认证'])


@router.post('/wx-login', summary='微信登录并绑定手机号')
def wx_login(payload: WxLoginIn, db: Session = Depends(get_db)) -> dict:
    result = auth_service.login_by_wechat(db, payload.code, payload.phone)
    return ok(dump(result))


@router.post('/admin-login', summary='后台账号密码登录')
def admin_login(payload: AdminLoginIn, db: Session = Depends(get_db)) -> dict:
    result = auth_service.login_by_admin(db, payload.account, payload.password)
    return ok(dump(result))


@router.get('/me', summary='获取当前用户')
def me(user: User = Depends(get_current_user)) -> dict:
    return ok(dump(auth_service.to_user_out(user)))


@router.put('/password', summary='修改密码')
def change_password(
    payload: PasswordIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    auth_service.change_password(db, user, payload.old_password, payload.new_password)
    return ok()

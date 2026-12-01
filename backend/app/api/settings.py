"""
api/settings.py —— 系统设置接口
对应 doc/API接口文档.md 第 7 节。
"""

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import SettingIn
from app.schemas.common import dump
from app.services import settings_service

router = APIRouter(prefix='/settings', tags=['系统设置'])

# 员工可见的设置项
STAFF_VISIBLE_KEYS = {
    'reservation_deadline_time',
    'meal_time_breakfast',
    'meal_time_lunch',
    'meal_time_dinner',
}


@router.get('', summary='读取设置')
def get_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    rows = settings_service.list_settings(db)
    if user.role not in (UserRole.ADMIN, UserRole.CHEF):
        rows = [row for row in rows if row.key in STAFF_VISIBLE_KEYS]
    return ok([dump(SettingIn(key=row.key, value=row.value)) for row in rows])


@router.put('', summary='更新设置')
def update_settings(
    items: list[SettingIn] = Body(...),
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    settings_service.update_settings(db, [(item.key, item.value) for item in items])
    return ok()

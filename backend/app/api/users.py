"""
api/users.py —— 用户接口
员工侧：口味偏好、个人资料
后台：用户增删改查、部门分配、重置密码、停用、解绑微信
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import TastePreference, User
from app.schemas.auth import (
    AvatarIn,
    PasswordResetIn,
    ProfileIn,
    TasteIn,
    TasteOut,
    UserCreateIn,
    UserStatusIn,
    UserUpdateIn,
)
from app.schemas.common import dump
from app.services import user_service
from app.utils.images import validate_owned_images

router = APIRouter(prefix='/users', tags=['用户'])


def _split_tags(text: str | None) -> list[str]:
    """逗号分隔字符串转列表"""
    return [item for item in (text or '').split(',') if item]


def _join_tags(tags: list[str]) -> str:
    """列表转逗号分隔字符串，去重并去空"""
    seen: list[str] = []
    for tag in tags:
        value = tag.strip()
        if value and value not in seen:
            seen.append(value)
    return ','.join(seen)


# ===== 员工侧 =====

@router.get('/me/taste', summary='我的口味偏好')
def get_taste(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    row = db.query(TastePreference).filter(TastePreference.user_id == user.id).first()
    if not row:
        return ok(dump(TasteOut()))
    return ok(dump(TasteOut(preference=_split_tags(row.preference), taboo=_split_tags(row.taboo))))


@router.put('/me/taste', summary='保存口味偏好')
def save_taste(
    payload: TasteIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    row = db.query(TastePreference).filter(TastePreference.user_id == user.id).first()
    if not row:
        row = TastePreference(user_id=user.id)
        db.add(row)
    row.preference = _join_tags(payload.preference)
    row.taboo = _join_tags(payload.taboo)
    db.commit()
    return ok()


@router.put('/me/profile', summary='绑定个人信息（首次登录）')
def update_profile(
    payload: ProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    user.gender = payload.gender
    if payload.avatar_url:
        validate_owned_images(db, user, [payload.avatar_url])
        user.avatar_url = payload.avatar_url
    db.commit()
    return ok()


@router.put('/me/avatar', summary='单独更新头像')
def update_avatar(
    payload: AvatarIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """头像与性别解耦，避免未完善资料时误改性别"""
    validate_owned_images(db, user, [payload.avatar_url])
    user.avatar_url = payload.avatar_url
    db.commit()
    return ok()


# ===== 后台管理 =====

@router.get('', summary='用户列表')
def list_users(
    keyword: str | None = None,
    department_id: int | None = Query(default=None, alias='departmentId'),
    role: str | None = None,
    gender: str | None = Query(default=None, pattern='^(male|female)$'),
    is_active: bool | None = Query(default=None, alias='isActive'),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = user_service.list_users(
        db, keyword, department_id, role, gender, is_active, page, page_size
    )
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.post('', summary='新增用户')
def create_user(
    payload: UserCreateIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user_id = user_service.create_user(db, payload)
    return ok({'id': user_id})


@router.put('/{user_id}', summary='修改用户')
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user_service.update_user(db, user_id, payload)
    return ok()


@router.put('/{user_id}/password', summary='重置密码')
def reset_password(
    user_id: int,
    payload: PasswordResetIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user_service.reset_password(db, user_id, payload.password)
    return ok()


@router.put('/{user_id}/status', summary='启用 / 停用账号')
def set_status(
    user_id: int,
    payload: UserStatusIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user_service.set_active(db, user_id, payload.is_active)
    return ok()


@router.delete('/{user_id}/openid', summary='解绑微信')
def unbind_openid(
    user_id: int,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user_service.unbind_openid(db, user_id)
    return ok()

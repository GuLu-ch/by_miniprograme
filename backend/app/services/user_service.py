"""
user_service.py —— 后台用户管理
创建 / 编辑 / 停用 / 重置密码 / 解绑微信 / 部门分配。
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.core.response import paginate
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import Department, User
from app.schemas.auth import DepartmentOut, UserAdminOut, UserCreateIn, UserUpdateIn
from app.utils.privacy import mask_phone

logger = logging.getLogger(__name__)


def to_admin_out(user: User) -> UserAdminOut:
    """ORM 用户转后台输出模型"""
    return UserAdminOut(
        id=user.id,
        name=user.name,
        phone=user.phone,
        role=user.role,
        gender=user.gender,
        avatar_url=user.avatar_url or '',
        is_active=bool(user.is_active),
        openid_bound=bool(user.openid),
        departments=[DepartmentOut(id=item.id, name=item.name) for item in user.departments],
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _load_departments(db: Session, department_ids: list[int]) -> list[Department]:
    """校验并加载部门"""
    if not department_ids:
        return []
    unique_ids = list(dict.fromkeys(department_ids))
    departments = db.query(Department).filter(Department.id.in_(unique_ids)).all()
    if len(departments) != len(unique_ids):
        raise bad_request(2001, '存在无效的部门 ID')
    return departments


def list_users(
    db: Session,
    keyword: str | None,
    department_id: int | None,
    role: str | None,
    gender: str | None,
    is_active: bool | None,
    page: int,
    page_size: int,
) -> tuple[int, list[UserAdminOut]]:
    """用户列表（按姓名/手机号搜索，可按部门、角色、性别、状态筛选）"""
    query = db.query(User)
    if keyword:
        like = f'%{keyword}%'
        query = query.filter((User.name.like(like)) | (User.phone.like(like)))
    if role:
        query = query.filter(User.role == role)
    if gender:
        query = query.filter(User.gender == gender)
    if is_active is not None:
        query = query.filter(User.is_active.is_(is_active))
    if department_id:
        query = query.filter(User.departments.any(Department.id == department_id))

    query = query.order_by(User.id)
    total, rows = paginate(query, page, page_size)
    return total, [to_admin_out(row) for row in rows]


def create_user(db: Session, payload: UserCreateIn) -> int:
    """新增用户"""
    if db.query(User).filter(User.phone == payload.phone).first():
        raise bad_request(2001, '该手机号已存在')

    # 管理员 / 厨师必须设置密码
    if payload.role in (UserRole.ADMIN, UserRole.CHEF) and not payload.password:
        raise bad_request(2001, '管理员与厨师账号必须设置密码')

    user = User(
        name=payload.name.strip(),
        phone=payload.phone,
        role=payload.role,
        gender=payload.gender or None,
        avatar_url=payload.avatar_url or None,
        password_hash=hash_password(payload.password) if payload.password else None,
    )
    user.departments = _load_departments(db, payload.department_ids)
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info('新增用户 id=%s phone=%s role=%s', user.id, mask_phone(user.phone), user.role)
    return user.id


def update_user(db: Session, user_id: int, payload: UserUpdateIn) -> None:
    """修改用户信息与部门"""
    user = db.get(User, user_id)
    if not user:
        raise not_found('用户不存在')

    duplicated = db.query(User).filter(User.phone == payload.phone, User.id != user_id).first()
    if duplicated:
        raise bad_request(2001, '该手机号已被其他用户使用')

    user.name = payload.name.strip()
    user.phone = payload.phone
    user.role = payload.role
    # 未传字段保持原值，传空字符串则显式清空头像/性别
    if 'gender' in payload.model_fields_set:
        user.gender = payload.gender or None
    if 'avatar_url' in payload.model_fields_set:
        user.avatar_url = payload.avatar_url or None
    user.departments = _load_departments(db, payload.department_ids)
    db.commit()
    logger.info('修改用户 id=%s phone=%s role=%s gender=%s', user_id, mask_phone(user.phone), user.role, user.gender)


def reset_password(db: Session, user_id: int, password: str) -> None:
    """重置后台登录密码"""
    user = db.get(User, user_id)
    if not user:
        raise not_found('用户不存在')
    if user.role not in (UserRole.ADMIN, UserRole.CHEF):
        raise bad_request(2001, '该用户不是后台账号，无需密码')
    user.password_hash = hash_password(password)
    user.token_version = int(user.token_version or 0) + 1
    db.commit()
    logger.info('重置密码 id=%s', user_id)


def set_active(db: Session, user_id: int, is_active: bool) -> None:
    """启用 / 停用账号"""
    user = db.get(User, user_id)
    if not user:
        raise not_found('用户不存在')
    user.is_active = is_active
    # 停用或重新启用时让旧 token 失效，避免停用前的凭证在恢复后被复用
    user.token_version = int(user.token_version or 0) + 1
    db.commit()
    logger.info('账号状态 id=%s is_active=%s', user_id, is_active)


def unbind_openid(db: Session, user_id: int) -> None:
    """解绑微信（员工换微信后重新绑定）"""
    user = db.get(User, user_id)
    if not user:
        raise not_found('用户不存在')
    if not user.openid:
        raise bad_request(2001, '该用户尚未绑定微信')
    user.openid = None
    user.token_version = int(user.token_version or 0) + 1
    db.commit()
    logger.info('解绑微信 id=%s', user_id)

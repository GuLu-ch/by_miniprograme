"""
auth_service.py —— 登录与用户信息
微信登录的健壮性：
1. 参数级去重（同 code 重复提交直接复用上次结果，避免 code 已用报错）
2. 绑定操作使用数据库唯一约束兜底并发，冲突时回滚并给出可读提示
3. token 失效/账号停用/已换微信等场景分别处理
"""

import logging
import time

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ApiException, bad_request, forbidden, not_found
from app.core.security import create_token, decode_token_details, hash_password, verify_password
from app.models.enums import UserRole
from app.models.user import Department, User
from app.schemas.auth import DepartmentOut, LoginOut, UserOut
from app.utils.privacy import mask_phone
from app.utils.wechat import code_to_openid

logger = logging.getLogger(__name__)

# code -> user_id 短期缓存：wx.login 的 code 一次性，5 分钟内重复提交直接复用结果
_code_cache: dict[str, tuple[int, float]] = {}
_CODE_TTL_SECONDS = 280  # 微信 code 有效期 5 分钟，留 20 秒余量


def to_user_out(user: User) -> UserOut:
    """ORM 用户转输出模型"""
    return UserOut(
        id=user.id,
        name=user.name,
        phone=user.phone,
        role=user.role,
        gender=user.gender,
        avatar_url=user.avatar_url or '',
        departments=[DepartmentOut(id=d.id, name=d.name) for d in user.departments],
    )


def get_user_or_404(db: Session, user_id: int) -> User:
    """按 id 取用户"""
    user = db.get(User, user_id)
    if not user:
        raise not_found('用户不存在')
    return user


def _cleanup_code_cache() -> None:
    """清理过期的 code 缓存"""
    now = time.time()
    expired = [key for key, (_, cached_at) in _code_cache.items() if now - cached_at > _CODE_TTL_SECONDS]
    for key in expired:
        _code_cache.pop(key, None)


def login_by_wechat(db: Session, code: str, phone: str) -> LoginOut:
    """微信登录并绑定手机号（幂等：同 code 短时间内重复提交返回同一用户）"""
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        raise bad_request(2002, '该手机号未登记，请联系管理员')
    if not user.is_active:
        raise forbidden('账号已停用，请联系管理员')

    # 同 code 重复提交（网络重试/双击）：直接复用上次的登录用户，不再次消耗 code
    _cleanup_code_cache()
    cached = _code_cache.get(code)
    if cached is not None:
        cached_user_id, _ = cached
        if cached_user_id == user.id:
            return LoginOut(
                token=create_token(user.id, user.token_version or 0),
                user=to_user_out(user),
                is_first_login=user.gender is None,
            )
        # 同 code 换了手机号：微信侧会拒绝，这里直接按正常流程走，由微信接口返回错误

    openid = code_to_openid(code, phone)

    # 手机号已绑定其他微信：提示换微信或联系管理员解绑
    if user.openid and user.openid != openid:
        raise bad_request(2003, '该手机号已绑定其他微信，请使用绑定的微信登录，或联系管理员解绑')

    # 当前微信已绑定其他手机号
    bound = db.query(User).filter(User.openid == openid, User.id != user.id).first()
    if bound:
        logger.warning('微信绑定冲突 openid 已绑定其他账号 user_id=%s phone=%s', bound.id, mask_phone(phone))
        raise bad_request(2004, '当前微信已绑定其他账号，请更换微信或联系管理员解绑')

    # 首次登录（未填写性别）需要引导完善信息
    is_first_login = user.gender is None

    if not user.openid:
        # 条件更新保证同一手机号只能被第一个微信成功绑定，避免并发覆盖
        result = db.execute(
            update(User)
            .where(User.id == user.id, User.openid.is_(None))
            .values(openid=openid)
        )
        if result.rowcount == 0:
            db.rollback()
            db.refresh(user)
            if user.openid and user.openid != openid:
                raise bad_request(2003, '该手机号刚刚被其他微信绑定，请刷新后重试')
            raise ApiException(2001, '登录冲突，请重试')
        try:
            db.commit()
        except IntegrityError as exc:
            # 同一微信并发绑定其他手机号：openid 唯一约束兜底
            db.rollback()
            db.refresh(user)
            raise bad_request(2004, '当前微信刚刚绑定了其他手机号，请刷新后重试') from exc
        db.refresh(user)

    _code_cache[code] = (user.id, time.time())
    logger.info('微信登录成功 user_id=%s phone=%s first_login=%s', user.id, mask_phone(phone), is_first_login)

    return LoginOut(
        token=create_token(user.id, user.token_version or 0),
        user=to_user_out(user),
        is_first_login=is_first_login,
    )


def login_by_admin(db: Session, account: str, password: str) -> LoginOut:
    """后台账号密码登录（仅管理员与厨师）"""
    user = db.query(User).filter(User.phone == account).first()
    if not user or not verify_password(password, user.password_hash):
        raise bad_request(2001, '账号或密码错误')
    if user.role not in (UserRole.ADMIN, UserRole.CHEF):
        raise forbidden('该账号无后台登录权限')
    if not user.is_active:
        raise forbidden('账号已停用，请联系管理员')

    logger.info('后台登录成功 user_id=%s role=%s account=%s', user.id, user.role, mask_phone(account))
    return LoginOut(
        token=create_token(user.id, user.token_version or 0),
        user=to_user_out(user),
        is_first_login=False,
    )


def change_password(db: Session, user: User, old_password: str, new_password: str) -> None:
    """修改密码"""
    if not verify_password(old_password, user.password_hash):
        raise bad_request(2001, '原密码错误')
    user.password_hash = hash_password(new_password)
    # 修改密码后使该账号此前签发的 token 全部失效
    user.token_version = int(user.token_version or 0) + 1
    db.commit()
    logger.info('修改密码 user_id=%s', user.id)


def ensure_admin(db: Session, user: User) -> None:
    """校验管理员权限（供 service 内部使用）"""
    if user.role != UserRole.ADMIN:
        raise forbidden('需要管理员权限')


def assign_departments(db: Session, user: User, department_ids: list[int]) -> None:
    """设置用户所属部门"""
    departments = db.query(Department).filter(Department.id.in_(department_ids)).all() if department_ids else []
    user.departments = departments
    db.commit()


def verify_token_user(db: Session, token: str) -> User | None:
    """校验 token 并返回用户（供需要二次校验的场景使用）"""
    details = decode_token_details(token)
    if details is None:
        return None
    user_id, token_version = details
    user = db.get(User, user_id)
    if not user or not user.is_active or int(user.token_version or 0) != token_version:
        return None
    return user

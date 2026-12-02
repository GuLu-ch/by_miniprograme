"""
wish_service.py —— 心愿菜单
"""

import logging

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.exceptions import not_found
from app.models.canteen import WishMenu
from app.models.enums import WishStatus
from app.models.user import User
from app.schemas.canteen import WishOut
from app.schemas.common import format_datetime

logger = logging.getLogger(__name__)


def create(db: Session, user: User, dish_name: str, reason: str | None) -> None:
    """提交心愿菜单"""
    row = WishMenu(
        user_id=user.id,
        dish_name=dish_name.strip(),
        reason=(reason or '').strip() or None,
        status=WishStatus.PENDING,
    )
    db.add(row)
    db.commit()
    logger.info('提交心愿菜单 wish_id=%s user_id=%s dish=%s', row.id, user.id, row.dish_name)


def mine(db: Session, user: User) -> list[WishOut]:
    """我的心愿菜单"""
    rows = (
        db.query(WishMenu)
        .filter(WishMenu.user_id == user.id)
        .order_by(WishMenu.created_at.desc())
        .all()
    )
    return [
        WishOut(
            id=row.id,
            dish_name=row.dish_name,
            reason=row.reason,
            status=row.status,
            created_at=row.created_at,
        )
        for row in rows
    ]


def list_for_admin(
    db: Session,
    page: int,
    page_size: int,
    status: str | None = None,
    keyword: str | None = None,
) -> tuple[int, list[dict]]:
    """后台心愿菜单列表（含提交人姓名，便于查看）"""
    query = db.query(WishMenu, User.name).join(User, WishMenu.user_id == User.id)
    if status:
        query = query.filter(WishMenu.status == status)
    if keyword:
        like = f'%{keyword.strip()}%'
        query = query.filter(
            or_(
                WishMenu.dish_name.like(like),
                WishMenu.reason.like(like),
                User.name.like(like),
            )
        )
    query = query.order_by(WishMenu.created_at.desc())
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    items = [
        {
            'id': row.id,
            'dishName': row.dish_name,
            'reason': row.reason,
            'status': row.status,
            'createdAt': format_datetime(row.created_at),
            'userName': user_name,
        }
        for row, user_name in rows
    ]
    return total, items


def update_status(db: Session, wish_id: int, status: str) -> None:
    """更新心愿状态（管理员查看后标记）"""
    row = db.get(WishMenu, wish_id)
    if not row:
        raise not_found('心愿菜单不存在')
    if row.status in ('adopted', 'rejected') and status in ('pending', 'read'):
        raise not_found('已处理的心愿菜单不能回退状态')
    row.status = status
    db.commit()
    logger.info('更新心愿状态 wish_id=%s status=%s', wish_id, status)

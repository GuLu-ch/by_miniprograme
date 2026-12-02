"""
feedback_service.py —— 食堂意见反馈（匿名）
数据库保留 user_id，但对外查询一律不返回提交人信息。
"""

import logging

from sqlalchemy.orm import Session

from app.models.canteen import CanteenFeedback
from app.models.enums import FeedbackStatus
from app.models.user import User
from app.schemas.canteen import FeedbackOut

logger = logging.getLogger(__name__)


def create(db: Session, user: User, content: str) -> None:
    """提交反馈"""
    row = CanteenFeedback(user_id=user.id, content=content.strip(), status=FeedbackStatus.PENDING)
    db.add(row)
    db.commit()
    logger.info('提交食堂反馈 feedback_id=%s user_id=%s', row.id, user.id)


def mine(db: Session, user: User) -> list[FeedbackOut]:
    """我的反馈记录"""
    rows = (
        db.query(CanteenFeedback)
        .filter(CanteenFeedback.user_id == user.id)
        .order_by(CanteenFeedback.created_at.desc())
        .all()
    )
    return [
        FeedbackOut(id=row.id, content=row.content, status=row.status, created_at=row.created_at)
        for row in rows
    ]


def list_for_admin(
    db: Session,
    page: int,
    page_size: int,
    status: str | None = None,
    keyword: str | None = None,
) -> tuple[int, list[FeedbackOut]]:
    """后台反馈列表（不包含 user_id / 姓名 / 手机号）"""
    query = db.query(CanteenFeedback)
    if status:
        query = query.filter(CanteenFeedback.status == status)
    if keyword:
        query = query.filter(CanteenFeedback.content.like(f'%{keyword.strip()}%'))
    query = query.order_by(CanteenFeedback.created_at.desc())
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return total, [
        FeedbackOut(id=row.id, content=row.content, status=row.status, created_at=row.created_at)
        for row in rows
    ]


def update_status(db: Session, feedback_id: int, status: str) -> None:
    """更新反馈处理状态"""
    row = db.get(CanteenFeedback, feedback_id)
    if not row:
        raise not_found('反馈记录不存在')
    row.status = status
    db.commit()
    logger.info('更新反馈状态 feedback_id=%s status=%s', feedback_id, status)

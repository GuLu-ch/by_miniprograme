"""
api/feedback.py —— 食堂意见反馈
对应 doc/API接口文档.md 第 5.11–5.14 节。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import FeedbackIn, FeedbackStatusIn
from app.schemas.common import dump
from app.services import feedback_service

router = APIRouter(prefix='/feedback', tags=['食堂反馈'])


@router.post('', summary='提交意见反馈（匿名）')
def create_feedback(
    payload: FeedbackIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    feedback_service.create(db, user, payload.content)
    return ok()


@router.get('/mine', summary='我的反馈记录')
def my_feedback(
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in feedback_service.mine(db, user)])


@router.get('', summary='反馈列表（后台，匿名）')
def list_feedback(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    status: str | None = Query(default=None, pattern='^(pending|read|resolved)$'),
    keyword: str | None = None,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = feedback_service.list_for_admin(db, page, page_size, status, keyword)
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.put('/{feedback_id}', summary='更新反馈状态')
def update_feedback(
    feedback_id: int,
    payload: FeedbackStatusIn,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    feedback_service.update_status(db, feedback_id, payload.status)
    return ok()

"""
api/quarterly.py —— 季度任务与任务打卡
对应 doc/API接口文档.md 第 6.10–6.14 节。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.checkin import QuarterlyTaskIn, ReviewIn, TaskCheckinIn
from app.schemas.common import dump
from app.services import quarterly_service

router = APIRouter(tags=['季度任务'])


# ===== 季度任务 =====

@router.get('/quarterly-tasks', summary='季度任务列表')
def list_tasks(
    month: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in quarterly_service.list_tasks(db, user, month)])


@router.post('/quarterly-tasks', summary='发布季度任务')
def create_task(
    payload: QuarterlyTaskIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    quarterly_service.create_task(db, payload)
    return ok()


@router.put('/quarterly-tasks/{task_id}', summary='修改季度任务')
def update_task(
    task_id: int,
    payload: QuarterlyTaskIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    quarterly_service.update_task(db, task_id, payload)
    return ok()


@router.delete('/quarterly-tasks/{task_id}', summary='删除季度任务')
def delete_task(
    task_id: int,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    quarterly_service.delete_task(db, task_id)
    return ok()


# ===== 任务打卡 =====

@router.post('/task-checkins', summary='提交季度任务打卡')
def create_checkin(
    payload: TaskCheckinIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    quarterly_service.create_checkin(db, user, payload)
    return ok()


@router.get('/task-checkins/mine', summary='我的任务打卡记录')
def my_checkins(
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in quarterly_service.my_checkins(db, user)])


@router.get('/task-checkins', summary='任务打卡审核列表')
def list_checkins(
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = quarterly_service.list_for_review(db, status, page, page_size)
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.put('/task-checkins/{checkin_id}/review', summary='审核任务打卡')
def review_checkin(
    checkin_id: int,
    payload: ReviewIn,
    user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    quarterly_service.review_checkin(db, checkin_id, payload.status, payload.reject_reason, user.id)
    return ok()

"""
api/exercise.py —— 运动任务、运动打卡、请假
对应 doc/API接口文档.md 第 6.1–6.9 节。
"""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.checkin import ExerciseCheckinIn, ExerciseTaskIn, LeaveIn, ReviewIn
from app.schemas.common import dump
from app.services import exercise_service

router = APIRouter(tags=['运动打卡'])


# ===== 运动任务 =====

@router.get('/exercise-tasks', summary='运动任务列表')
def list_tasks(
    start_date: date | None = Query(default=None, alias='startDate', description='该周任意一天'),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in exercise_service.list_tasks(db, user, start_date)])


@router.post('/exercise-tasks', summary='发布运动任务')
def create_task(
    payload: ExerciseTaskIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    exercise_service.create_task(db, payload)
    return ok()


@router.put('/exercise-tasks/{task_id}', summary='修改运动任务')
def update_task(
    task_id: int,
    payload: ExerciseTaskIn,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    exercise_service.update_task(db, task_id, payload)
    return ok()


@router.delete('/exercise-tasks/{task_id}', summary='删除运动任务')
def delete_task(
    task_id: int,
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    exercise_service.delete_task(db, task_id)
    return ok()


# ===== 运动打卡 =====

@router.post('/exercise-checkins', summary='提交运动打卡')
def create_checkin(
    payload: ExerciseCheckinIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    checkin_id = exercise_service.create_checkin(db, user, payload)
    return ok({'id': checkin_id, 'status': 'pending'})


@router.get('/exercise-checkins/mine', summary='我的运动打卡记录')
def my_checkins(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = exercise_service.my_checkins(db, user, page, page_size)
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.get('/exercise-checkins', summary='运动打卡审核列表')
def list_checkins(
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = exercise_service.list_for_review(db, status, page, page_size)
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.put('/exercise-checkins/{checkin_id}/review', summary='审核运动打卡')
def review_checkin(
    checkin_id: int,
    payload: ReviewIn,
    user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    exercise_service.review_checkin(db, checkin_id, payload.status, payload.reject_reason, user.id)
    return ok()


# ===== 请假 =====

@router.post('/leave', summary='提交请假（女生每月一周）')
def create_leave(
    payload: LeaveIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    exercise_service.create_leave(db, user, payload)
    return ok()


@router.get('/leave/mine', summary='我的请假记录')
def my_leaves(
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in exercise_service.my_leaves(db, user)])


@router.get('/leave', summary='请假审核列表')
def list_leaves(
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    _user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = exercise_service.list_leaves(db, status, page, page_size)
    return ok({'total': total, 'list': [dump(item) for item in items]})


@router.put('/leave/{leave_id}/review', summary='审核请假')
def review_leave(
    leave_id: int,
    payload: ReviewIn,
    user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    exercise_service.review_leave(db, leave_id, payload.status, payload.reject_reason, user.id)
    return ok()

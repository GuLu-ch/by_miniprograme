"""
api/ratings.py —— 餐次评价
对应 doc/API接口文档.md 第 5.15–5.16 节。
"""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import RatingIn
from app.schemas.common import dump
from app.services import rating_service
from app.utils.date_utils import monday_of

router = APIRouter(prefix='/ratings', tags=['餐次评价'])


@router.get('/available', summary='可评价的餐次')
def available(
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in rating_service.available(db, user)])


@router.get('/overview', summary='最近 N 天评价总览')
def overview(
    days: int = Query(default=7, ge=1, le=30),
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in rating_service.overview(db, user, days)])


@router.get('/stats', summary='评价统计（后台）')
def stats(
    start_date: date = Query(alias='startDate', description='该周任意一天'),
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in rating_service.week_stats(db, monday_of(start_date))])


@router.post('', summary='提交餐次评价')
def create_rating(
    payload: RatingIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    rating_service.create(db, user, payload.menu_id, payload.rating, payload.reason)
    return ok()

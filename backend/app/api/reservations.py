"""
api/reservations.py —— 就餐预约接口
对应 doc/API接口文档.md 第 5.7–5.9 节。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import BatchReservationIn, ReservationIn
from app.schemas.common import dump
from app.services import reservation_service
from app.utils.date_utils import monday_of

from datetime import date

router = APIRouter(prefix='/reservations', tags=['就餐预约'])


@router.post('', summary='预约 / 取消预约')
def reserve(
    payload: ReservationIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    reservation_service.reserve(db, user, payload.menu_id, payload.action)
    return ok()


@router.post('/batch', summary='批量预约')
def reserve_batch(
    payload: BatchReservationIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    result = reservation_service.reserve_batch(db, user, payload.menu_ids)
    return ok(dump(result))


@router.get('/mine', summary='我的预约记录')
def mine(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = reservation_service.my_reservations(db, user, page, page_size)
    return ok({'total': total, 'list': [dump(item) for item in items]})

@router.get('/stats', summary='每日就餐统计')
def stats(
    start_date: date = Query(alias='startDate', description='该周任意一天'),
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return ok(reservation_service.week_stats(db, monday_of(start_date)))
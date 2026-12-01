"""
api/votes.py —— 菜品投票
对应 doc/API接口文档.md 第 5.17–5.19 节。
一周统一用起始日期（startDate）表示，不使用周序号。
"""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import VoteIn
from app.schemas.common import dump
from app.services import vote_service
from app.utils.date_utils import monday_of, today_cn

router = APIRouter(prefix='/votes', tags=['菜品投票'])


@router.post('', summary='提交某天的菜品投票')
def submit_votes(
    payload: VoteIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    vote_service.submit(db, user, payload.start_date, payload.dish_ids)
    return ok()


@router.get('/mine', summary='我的投票记录（按天）')
def my_votes(
    start_date: date | None = Query(default=None, alias='startDate', description='该周任意一天，不传则返回全部'),
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in vote_service.mine(db, user, start_date)])


@router.get('/board', summary='本周投票面板（按天/餐次）')
def vote_board(
    start_date: date | None = Query(default=None, alias='startDate', description='该周任意一天，默认本周'),
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    monday = monday_of(start_date or today_cn())
    return ok([dump(item) for item in vote_service.board(db, user, monday)])


@router.get('/stats', summary='投票统计（后台）')
def vote_stats(
    start_date: date = Query(alias='startDate', description='该周任意一天'),
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    return ok(vote_service.stats(db, start_date))

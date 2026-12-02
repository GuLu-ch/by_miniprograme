"""
api/wishes.py —— 心愿菜单
对应 doc/API接口文档.md 第 5.20–5.23 节。
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import WishIn, WishStatusIn
from app.schemas.common import dump
from app.services import wish_service

router = APIRouter(prefix='/wishes', tags=['心愿菜单'])


@router.post('', summary='提交心愿菜单')
def create_wish(
    payload: WishIn,
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    wish_service.create(db, user, payload.dish_name, payload.reason)
    return ok()


@router.get('/mine', summary='我的心愿菜单')
def my_wishes(
    user: User = Depends(require_roles(UserRole.STAFF)),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in wish_service.mine(db, user)])


@router.get('', summary='心愿列表（后台）')
def list_wishes(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias='pageSize', ge=1, le=100),
    status: str | None = Query(default=None, pattern='^(pending|read|adopted|rejected)$'),
    keyword: str | None = None,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    total, items = wish_service.list_for_admin(db, page, page_size, status, keyword)
    return ok({'total': total, 'list': items})


@router.put('/{wish_id}', summary='更新心愿状态')
def update_wish(
    wish_id: int,
    payload: WishStatusIn,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    wish_service.update_status(db, wish_id, payload.status)
    return ok()

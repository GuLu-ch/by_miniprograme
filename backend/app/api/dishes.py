"""
api/dishes.py —— 菜品库接口
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import DishIn
from app.schemas.common import dump
from app.services import dish_service

router = APIRouter(prefix='/dishes', tags=['菜品'])


@router.get('', summary='菜品列表')
def list_dishes(
    keyword: str | None = None,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return ok([dump(item) for item in dish_service.list_dishes(db, keyword)])


@router.post('', summary='新增菜品')
def create_dish(
    payload: DishIn,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    dish_id = dish_service.create_dish(db, payload)
    return ok({'id': dish_id})


@router.put('/{dish_id}', summary='修改菜品')
def update_dish(
    dish_id: int,
    payload: DishIn,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    dish_service.update_dish(db, dish_id, payload)
    return ok()


@router.delete('/{dish_id}', summary='删除菜品')
def delete_dish(
    dish_id: int,
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    dish_service.delete_dish(db, dish_id)
    return ok()

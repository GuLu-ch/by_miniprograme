"""
dish_service.py —— 菜品库管理
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.canteen import Dish, DishVote, MenuItem
from app.schemas.canteen import DishIn, DishOut

logger = logging.getLogger(__name__)


def to_dish_out(dish: Dish) -> DishOut:
    """ORM 转输出"""
    return DishOut(id=dish.id, name=dish.name, category=dish.category, image_url=dish.image_url)


def list_dishes(db: Session, keyword: str | None = None) -> list[DishOut]:
    """菜品列表，可按名称搜索"""
    query = db.query(Dish)
    if keyword:
        query = query.filter(Dish.name.like(f'%{keyword}%'))
    return [to_dish_out(row) for row in query.order_by(Dish.id).all()]


def create_dish(db: Session, payload: DishIn) -> int:
    """新增菜品"""
    value = payload.name.strip()
    if db.query(Dish).filter(Dish.name == value).first():
        raise bad_request(2001, '菜品名称已存在')
    dish = Dish(name=value, category=payload.category, image_url=payload.image_url)
    db.add(dish)
    db.commit()
    db.refresh(dish)
    logger.info('新增菜品 id=%s name=%s', dish.id, value)
    return dish.id


def update_dish(db: Session, dish_id: int, payload: DishIn) -> None:
    """修改菜品"""
    dish = db.get(Dish, dish_id)
    if not dish:
        raise not_found('菜品不存在')
    value = payload.name.strip()
    duplicated = db.query(Dish).filter(Dish.name == value, Dish.id != dish_id).first()
    if duplicated:
        raise bad_request(2001, '菜品名称已存在')
    dish.name = value
    dish.category = payload.category
    dish.image_url = payload.image_url
    db.commit()
    logger.info('修改菜品 id=%s name=%s', dish_id, value)


def delete_dish(db: Session, dish_id: int) -> None:
    """删除菜品（已被菜单引用时禁止删除）"""
    dish = db.get(Dish, dish_id)
    if not dish:
        raise not_found('菜品不存在')
    used = db.query(MenuItem).filter(MenuItem.dish_id == dish_id).count()
    if used:
        raise bad_request(2001, '该菜品已被菜单引用，无法删除')
    voted = db.query(DishVote).filter(DishVote.dish_id == dish_id).count()
    if voted:
        raise bad_request(2001, '该菜品已有历史投票，无法删除')
    db.delete(dish)
    db.commit()
    logger.info('删除菜品 id=%s', dish_id)

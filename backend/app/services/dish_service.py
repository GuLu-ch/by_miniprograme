"""
dish_service.py —— 菜品管理
菜品不再单独维护页面，由菜单编辑时按菜名自动创建或更新分类。
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.canteen import Dish
from app.schemas.canteen import DishIn, DishOut

logger = logging.getLogger(__name__)


def to_dish_out(dish: Dish) -> DishOut:
    """ORM 转输出"""
    return DishOut(id=dish.id, name=dish.name, category=dish.category)


def list_dishes(db: Session) -> list[DishOut]:
    """菜品列表"""
    return [to_dish_out(row) for row in db.query(Dish).order_by(Dish.id).all()]


def create_dish(db: Session, payload: DishIn) -> int:
    """新增菜品"""
    value = payload.name.strip()
    if db.query(Dish).filter(Dish.name == value).first():
        raise bad_request(2001, '菜品名称已存在')
    dish = Dish(name=value, category=payload.category)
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
    db.commit()
    logger.info('修改菜品 id=%s name=%s', dish_id, value)

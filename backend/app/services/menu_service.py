"""
menu_service.py —— 菜单查询
负责周菜单、次日菜单的组装，以及预约截止时间计算。
"""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.models.canteen import Dish, MealMenu, MealReservation, MenuItem
from app.models.enums import MealType, ReservationStatus
from app.models.user import User
from app.schemas.canteen import DishOut, MealMenuOut, MenuDayOut, NextDayMenuOut, WeeklyMenuOut
from app.services.settings_service import get_deadline_time, get_meal_end
from app.utils.date_utils import deadline_of, is_weekend, next_meal_date, now_cn, today_cn


def _meals_of_day(db: Session, user: User, day: date, deadline_text: str) -> dict[str, MealMenuOut | None]:
    """组装某一天早中晚三餐的菜单与预约状态"""
    menus = db.query(MealMenu).filter(MealMenu.menu_date == day).all()
    menu_ids = [menu.id for menu in menus]

    reserved_ids: set[int] = set()
    if menu_ids:
        rows = (
            db.query(MealReservation)
            .filter(
                MealReservation.user_id == user.id,
                MealReservation.meal_menu_id.in_(menu_ids),
                MealReservation.status == ReservationStatus.BOOKED,
            )
            .all()
        )
        reserved_ids = {row.meal_menu_id for row in rows}

    deadline = deadline_of(day, deadline_text)
    deadline_passed = now_cn() > deadline
    by_type = {menu.meal_type: menu for menu in menus}

    result: dict[str, MealMenuOut | None] = {}
    for meal_type in MealType.ALL:
        menu = by_type.get(meal_type)
        # 没有菜单或菜品为空时返回 None，前端展示「暂无菜单」
        if not menu or not menu.items:
            result[meal_type] = None
            continue
        dishes = [
            DishOut(id=item.dish.id, name=item.dish.name, category=item.dish.category, image_url=item.dish.image_url)
            for item in sorted(menu.items, key=lambda item: item.sort_order)
        ]
        result[meal_type] = MealMenuOut(
            menu_id=menu.id,
            dishes=dishes,
            reserved=menu.id in reserved_ids,
            deadline=deadline,
            deadline_passed=deadline_passed,
        )
    return result


def get_weekly_menu(db: Session, user: User, monday: date) -> WeeklyMenuOut:
    """按周查询菜单（传入该周周一日期，固定周一到周五 5 天）"""
    deadline_text = get_deadline_time(db)
    days = [
        MenuDayOut(
            date=monday + timedelta(days=offset),
            weekday=offset + 1,
            meals=_meals_of_day(db, user, monday + timedelta(days=offset), deadline_text),
        )
        for offset in range(5)
    ]
    return WeeklyMenuOut(start_date=monday, days=days)


def is_meal_finished(db: Session, menu: MealMenu) -> bool:
    """该餐次是否已结束（按后台配置的供应时间判断）"""
    today = today_cn()
    if menu.menu_date < today:
        return True
    if menu.menu_date > today:
        return False
    hour, minute = get_meal_end(db, menu.meal_type)
    now = now_cn()
    return (now.hour, now.minute) >= (hour, minute)


def get_next_day_menu(db: Session, user: User) -> NextDayMenuOut:
    """次日菜单：周一到周四取明天，周五到周日取下周一"""
    target = next_meal_date(today_cn())
    deadline_text = get_deadline_time(db)
    return NextDayMenuOut(
        date=target,
        weekday=target.weekday() + 1,
        meals=_meals_of_day(db, user, target, deadline_text),
    )


def set_daily_menu(db: Session, user: User, day: date, meal_type: str, dish_ids: list[int]) -> None:
    """设置某日某餐菜单（整体替换菜品）"""
    if is_weekend(day):
        raise bad_request(2001, '食堂仅在工作日供餐')

    # 校验菜品全部存在
    unique_ids = list(dict.fromkeys(dish_ids))
    if unique_ids:
        found = db.query(Dish).filter(Dish.id.in_(unique_ids)).count()
        if found != len(unique_ids):
            raise bad_request(2001, '存在无效的菜品 ID')

    menu = db.query(MealMenu).filter(MealMenu.menu_date == day, MealMenu.meal_type == meal_type).first()
    if not menu:
        menu = MealMenu(menu_date=day, meal_type=meal_type, created_by=user.id)
        db.add(menu)
        db.flush()

    # 已有预约时禁止清空菜单，否则员工看不到餐次但统计仍计入备餐
    if not unique_ids:
        ensure_menu_can_clear(db, menu)

    # 整体替换：清空旧明细后按顺序重建
    menu.items.clear()
    for index, dish_id in enumerate(unique_ids):
        menu.items.append(MenuItem(dish_id=dish_id, sort_order=index))
    db.commit()


def ensure_menu_can_clear(db: Session, menu: MealMenu) -> None:
    """菜单即将被清空时，检查是否仍有有效预约。"""
    booked = (
        db.query(MealReservation)
        .filter(
            MealReservation.meal_menu_id == menu.id,
            MealReservation.status == ReservationStatus.BOOKED,
        )
        .count()
    )
    if booked:
        raise bad_request(2001, f'该餐次已有 {booked} 人预约，不能清空菜单')

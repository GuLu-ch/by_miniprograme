"""
rating_service.py —— 餐次评价
规则：
- 只能评价已结束的餐次（结束时间由系统设置 meal_time_* 决定）
- 评分支持半星，数据库中按「半星单位」存整数（1–10），对外返回 0.5–5
- 评分 ≤2 星必须填写原因
- 同一餐次只能评价一次
"""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.canteen import MealMenu, MealRating
from app.models.user import User
from app.schemas.canteen import RateableMealOut, RatingDayOut, RatingMealOut
from app.services import menu_service
from app.utils.date_utils import today_cn

MEAL_ORDER = ('breakfast', 'lunch', 'dinner')


def _is_finished(db: Session, menu: MealMenu) -> bool:
    """该餐次是否已经结束（复用菜单服务的判断，保证规则一致）"""
    return menu_service.is_meal_finished(db, menu)


def _score_of(rating_half: int) -> float:
    """半星单位转星级"""
    return rating_half / 2


def available(db: Session, user: User, days: int = 7) -> list[RateableMealOut]:
    """最近 N 天内已结束且未评价的餐次"""
    start: date = today_cn() - timedelta(days=days)
    rated_ids = {
        row.meal_menu_id
        for row in db.query(MealRating).filter(MealRating.user_id == user.id).all()
    }
    menus = (
        db.query(MealMenu)
        .filter(MealMenu.menu_date >= start, MealMenu.menu_date <= today_cn())
        .order_by(MealMenu.menu_date.desc(), MealMenu.meal_type)
        .all()
    )
    result: list[RateableMealOut] = []
    for menu in menus:
        if menu.id in rated_ids or not menu.items or not _is_finished(db, menu):
            continue
        result.append(RateableMealOut(menu_id=menu.id, date=menu.menu_date, meal_type=menu.meal_type))
    return result


def overview(db: Session, user: User, days: int = 7) -> list[RatingDayOut]:
    """最近 N 天的评价总览：按天分组，含每餐菜品、是否结束、是否已评价"""
    start: date = today_cn() - timedelta(days=days - 1)
    menus = (
        db.query(MealMenu)
        .filter(MealMenu.menu_date >= start, MealMenu.menu_date <= today_cn())
        .all()
    )
    ratings = {
        row.meal_menu_id: row
        for row in db.query(MealRating).filter(MealRating.user_id == user.id).all()
    }

    grouped: dict[date, dict[str, MealMenu]] = {}
    for menu in menus:
        grouped.setdefault(menu.menu_date, {})[menu.meal_type] = menu

    result: list[RatingDayOut] = []
    for menu_date in sorted(grouped.keys(), reverse=True):
        meals: dict[str, RatingMealOut | None] = {}
        for meal_type in MEAL_ORDER:
            menu = grouped[menu_date].get(meal_type)
            if not menu or not menu.items:
                meals[meal_type] = None
                continue
            rating = ratings.get(menu.id)
            meals[meal_type] = RatingMealOut(
                menu_id=menu.id,
                dishes=[item.dish.name for item in sorted(menu.items, key=lambda item: item.sort_order)],
                finished=_is_finished(db, menu),
                rated=rating is not None,
                rating=_score_of(rating.rating) if rating else None,
                reason=rating.reason if rating else None,
            )
        result.append(RatingDayOut(date=menu_date, weekday=menu_date.isoweekday(), meals=meals))
    return result


def create(db: Session, user: User, menu_id: int, rating: float, reason: str | None) -> None:
    """提交评价"""
    menu = db.get(MealMenu, menu_id)
    if not menu:
        raise not_found('餐次不存在')
    if not _is_finished(db, menu):
        raise bad_request(2001, '该餐次尚未结束，暂不能评价')

    # 只允许 0.5 的整数倍
    rating_half = int(round(rating * 2))
    if abs(rating * 2 - rating_half) > 1e-6 or rating_half < 1 or rating_half > 10:
        raise bad_request(2001, '评分必须为 0.5 的整数倍，且不超过 5 星')

    exists = (
        db.query(MealRating)
        .filter(MealRating.user_id == user.id, MealRating.meal_menu_id == menu_id)
        .first()
    )
    if exists:
        raise bad_request(2007, '已评价过该餐次')

    if rating <= 2 and not (reason and reason.strip()):
        raise bad_request(2006, '评分低于 3 星时请说明原因')

    db.add(
        MealRating(
            user_id=user.id,
            meal_menu_id=menu_id,
            rating=rating_half,
            reason=(reason or '').strip() or None,
        )
    )
    db.commit()

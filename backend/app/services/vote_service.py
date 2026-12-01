"""
vote_service.py —— 菜品投票
按「天」记录：用户可以对本周每一天分别投多道菜，重复提交会覆盖当天选择。
只有「已就餐结束」的餐次中的菜品才可投票。
对外一律用日期表示一周（不暴露 ISO 周序号）。
"""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.models.canteen import Dish, DishVote, MealMenu
from app.models.user import User
from app.schemas.canteen import DishOut, VoteBoardDayOut, VoteBoardMealOut, VoteRecordOut
from app.services import menu_service
from app.utils.date_utils import monday_of, week_key_of

MEAL_ORDER = ('breakfast', 'lunch', 'dinner')


def _votable_dish_ids(db: Session, vote_date: date) -> set[int]:
    """某天可投票的菜品：仅来自已结束的餐次"""
    menus = db.query(MealMenu).filter(MealMenu.menu_date == vote_date).all()
    result: set[int] = set()
    for menu in menus:
        if menu_service.is_meal_finished(db, menu):
            result.update(item.dish_id for item in menu.items)
    return result


def board(db: Session, user: User, monday: date) -> list[VoteBoardDayOut]:
    """投票面板：本周每天的餐次、菜品、是否已就餐、已投菜品"""
    week_end = monday + timedelta(days=4)
    votes = (
        db.query(DishVote)
        .filter(
            DishVote.user_id == user.id,
            DishVote.vote_date >= monday,
            DishVote.vote_date <= week_end,
        )
        .all()
    )
    voted_by_date: dict[date, set[int]] = {}
    for vote in votes:
        voted_by_date.setdefault(vote.vote_date, set()).add(vote.dish_id)

    result: list[VoteBoardDayOut] = []
    for offset in range(5):
        day = monday + timedelta(days=offset)
        menus = {
            menu.meal_type: menu
            for menu in db.query(MealMenu).filter(MealMenu.menu_date == day).all()
        }
        meals: dict[str, VoteBoardMealOut | None] = {}
        for meal_type in MEAL_ORDER:
            menu = menus.get(meal_type)
            if not menu or not menu.items:
                meals[meal_type] = None
                continue
            meals[meal_type] = VoteBoardMealOut(
                finished=menu_service.is_meal_finished(db, menu),
                dishes=[
                    DishOut(
                        id=item.dish.id,
                        name=item.dish.name,
                        category=item.dish.category,
                        image_url=item.dish.image_url,
                    )
                    for item in sorted(menu.items, key=lambda item: item.sort_order)
                ],
            )
        result.append(
            VoteBoardDayOut(
                date=day,
                weekday=day.isoweekday(),
                voted_dish_ids=sorted(voted_by_date.get(day, set())),
                meals=meals,
            )
        )
    return result


def submit(db: Session, user: User, vote_date: date, dish_ids: list[int]) -> None:
    """提交某一天的投票（覆盖该天已有记录）"""
    unique_ids = list(dict.fromkeys(dish_ids))
    if unique_ids:
        found = db.query(Dish).filter(Dish.id.in_(unique_ids)).count()
        if found != len(unique_ids):
            raise bad_request(2001, '存在无效的菜品 ID')

        votable = _votable_dish_ids(db, vote_date)
        if any(dish_id not in votable for dish_id in unique_ids):
            raise bad_request(2001, '所选菜品尚未就餐，暂不可投票')

    # week_key 仅作内部冗余存储，便于统计
    week_key = week_key_of(vote_date)
    db.query(DishVote).filter(DishVote.user_id == user.id, DishVote.vote_date == vote_date).delete()
    for dish_id in unique_ids:
        db.add(
            DishVote(
                user_id=user.id,
                dish_id=dish_id,
                vote_date=vote_date,
                week_key=week_key,
            )
        )
    db.commit()


def mine(db: Session, user: User, start_date: date | None = None) -> list[VoteRecordOut]:
    """我的投票记录，按天返回；传日期则只看该周"""
    query = (
        db.query(DishVote, Dish.name)
        .join(Dish, DishVote.dish_id == Dish.id)
        .filter(DishVote.user_id == user.id)
    )
    if start_date:
        monday = monday_of(start_date)
        query = query.filter(DishVote.vote_date >= monday, DishVote.vote_date <= monday + timedelta(days=4))
    rows = query.order_by(DishVote.vote_date.desc(), DishVote.id).all()

    grouped: dict[date, dict] = {}
    for vote, dish_name in rows:
        item = grouped.setdefault(vote.vote_date, {'ids': [], 'names': []})
        item['ids'].append(vote.dish_id)
        item['names'].append(dish_name)

    return [
        VoteRecordOut(date=vote_date, dish_ids=value['ids'], dishes=value['names'])
        for vote_date, value in sorted(grouped.items(), reverse=True)
    ]


def stats(db: Session, start_date: date) -> list[dict]:
    """当周投票统计（后台），按起始日期确定一周"""
    monday = monday_of(start_date)
    week_end = monday + timedelta(days=4)
    rows = (
        db.query(Dish.id, Dish.name, DishVote.id)
        .join(DishVote, DishVote.dish_id == Dish.id)
        .filter(DishVote.vote_date >= monday, DishVote.vote_date <= week_end)
        .all()
    )
    counter: dict[int, dict] = {}
    for dish_id, dish_name, _vote_id in rows:
        item = counter.setdefault(dish_id, {'dishId': dish_id, 'dishName': dish_name, 'count': 0})
        item['count'] += 1
    return sorted(counter.values(), key=lambda item: item['count'], reverse=True)

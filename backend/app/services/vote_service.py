"""
vote_service.py —— 菜品投票
按「周」记录：用户可跨天选择本周多道菜，整周提交会覆盖该周已有选择。
同一道菜一周只计一票；只有「已结束」餐次中的菜品才可投票。
对外一律用周一的 startDate 表示一周（不暴露 ISO 周序号）。
"""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import bad_request
from app.models.canteen import Dish, DishVote, MealMenu
from app.models.user import User
from app.schemas.canteen import DishOut, VoteBoardDayOut, VoteBoardMealOut, VoteRecordOut
from app.services import menu_service
from app.utils.date_utils import monday_of, week_key_of

MEAL_ORDER = ('breakfast', 'lunch', 'dinner')


def _votable_dish_ids(db: Session, monday: date) -> set[int]:
    """某一周可投票的菜品：仅来自本周已结束的餐次"""
    week_end = monday + timedelta(days=4)
    menus = (
        db.query(MealMenu)
        .filter(MealMenu.menu_date >= monday, MealMenu.menu_date <= week_end)
        .all()
    )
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
    # 投票按周保存，同一组已投菜品需要回显在本周每一天的菜品上
    week_voted_ids = {vote.dish_id for vote in votes}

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
                voted_dish_ids=sorted(week_voted_ids),
                meals=meals,
            )
        )
    return result


def submit(db: Session, user: User, monday: date, dish_ids: list[int]) -> None:
    """提交某一周的菜品投票（覆盖该周已有记录；同一道菜一周只计一票）"""
    monday = monday_of(monday)
    unique_ids = list(dict.fromkeys(dish_ids))
    if unique_ids:
        found = db.query(Dish).filter(Dish.id.in_(unique_ids)).count()
        if found != len(unique_ids):
            raise bad_request(2001, '存在无效的菜品 ID')

        votable = _votable_dish_ids(db, monday)
        if any(dish_id not in votable for dish_id in unique_ids):
            raise bad_request(2001, '所选菜品尚未就餐，暂不可投票')

    week_key = week_key_of(monday)
    # 按周整体覆盖，周末前可随时修改；vote_date 固定存周一
    db.query(DishVote).filter(
        DishVote.user_id == user.id,
        DishVote.week_key == week_key,
    ).delete(synchronize_session=False)
    for dish_id in unique_ids:
        db.add(
            DishVote(
                user_id=user.id,
                dish_id=dish_id,
                vote_date=monday,
                week_key=week_key,
            )
        )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise bad_request(2001, '投票提交冲突，请刷新后重试') from exc


def mine(db: Session, user: User, start_date: date | None = None) -> list[VoteRecordOut]:
    """我的投票记录，按周返回；传日期则只看该周"""
    query = (
        db.query(DishVote, Dish.name)
        .join(Dish, DishVote.dish_id == Dish.id)
        .filter(DishVote.user_id == user.id)
    )
    if start_date:
        week_key = week_key_of(monday_of(start_date))
        query = query.filter(DishVote.week_key == week_key)
    rows = query.order_by(DishVote.vote_date.desc(), DishVote.id).all()

    grouped: dict[str, dict] = {}
    for vote, dish_name in rows:
        key = vote.week_key
        item = grouped.setdefault(
            key,
            {'week_start': monday_of(vote.vote_date), 'ids': [], 'names': []},
        )
        item['ids'].append(vote.dish_id)
        item['names'].append(dish_name)

    return [
        VoteRecordOut(
            week_start=value['week_start'],
            dish_ids=value['ids'],
            dishes=value['names'],
        )
        for _key, value in sorted(grouped.items(), reverse=True)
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

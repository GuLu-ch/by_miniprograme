"""
canteen.py —— 食堂模块模型
菜品库、每日餐次菜单、菜单明细、预约、反馈、评价、投票、心愿菜单。
"""

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import FeedbackStatus, ReservationStatus, WishStatus
from app.utils.date_utils import now_cn


class Dish(Base):
    """菜品库"""

    __tablename__ = 'dishes'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    # 荤 / 素 / 汤 / 主食 / 小吃
    category = Column(String(30))
    image_url = Column(String(500))
    created_at = Column(DateTime, nullable=False, default=now_cn)


class MealMenu(Base):
    """某日某餐的菜单"""

    __tablename__ = 'meal_menus'
    __table_args__ = (UniqueConstraint('menu_date', 'meal_type', name='uq_menu_date_type'),)

    id = Column(Integer, primary_key=True)
    menu_date = Column(Date, nullable=False, index=True)
    meal_type = Column(String(10), nullable=False)
    created_by = Column(Integer, ForeignKey('users.id'))
    created_at = Column(DateTime, nullable=False, default=now_cn)
    updated_at = Column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)

    items = relationship('MenuItem', back_populates='menu', lazy='selectin', cascade='all, delete-orphan')


class MenuItem(Base):
    """菜单明细"""

    __tablename__ = 'menu_items'

    id = Column(Integer, primary_key=True)
    meal_menu_id = Column(Integer, ForeignKey('meal_menus.id'), nullable=False)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)

    menu = relationship('MealMenu', back_populates='items')
    dish = relationship('Dish', lazy='selectin')


class MealReservation(Base):
    """就餐预约"""

    __tablename__ = 'meal_reservations'
    __table_args__ = (UniqueConstraint('user_id', 'meal_menu_id', name='uq_reservation_user_menu'),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    meal_menu_id = Column(Integer, ForeignKey('meal_menus.id'), nullable=False)
    status = Column(String(10), nullable=False, default=ReservationStatus.BOOKED)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class CanteenFeedback(Base):
    """食堂意见反馈（匿名：user_id 仅入库，后台接口不返回）"""

    __tablename__ = 'canteen_feedbacks'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    content = Column(Text, nullable=False)
    status = Column(String(10), nullable=False, default=FeedbackStatus.PENDING)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class MealRating(Base):
    """餐次评价"""

    __tablename__ = 'meal_ratings'
    __table_args__ = (UniqueConstraint('user_id', 'meal_menu_id', name='uq_rating_user_menu'),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    meal_menu_id = Column(Integer, ForeignKey('meal_menus.id'), nullable=False)
    rating = Column(Integer, nullable=False)
    # 评分 ≤2 星时必填
    reason = Column(String(500))
    created_at = Column(DateTime, nullable=False, default=now_cn)


class DishVote(Base):
    """菜品投票（按周记录；同一用户在同一周对同一道菜只能投一票）"""

    __tablename__ = 'dish_votes'
    __table_args__ = (UniqueConstraint('user_id', 'dish_id', 'week_key', name='uq_vote_user_dish_week'),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    dish_id = Column(Integer, ForeignKey('dishes.id'), nullable=False)
    # 记录该周周一日期，对外统一通过 startDate 表示一周
    vote_date = Column(Date, nullable=False, index=True)
    # ISO 周标识，如 2026-W49（唯一约束与统计依据）
    week_key = Column(String(10), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class WishMenu(Base):
    """心愿菜单"""

    __tablename__ = 'wish_menus'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    dish_name = Column(String(100), nullable=False)
    reason = Column(String(500))
    status = Column(String(10), nullable=False, default=WishStatus.PENDING)
    created_at = Column(DateTime, nullable=False, default=now_cn)

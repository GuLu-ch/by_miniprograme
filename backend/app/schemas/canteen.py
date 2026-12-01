"""
canteen.py —— 食堂模块 Schema
"""

from datetime import date, datetime, timedelta

from pydantic import Field, field_validator

from app.schemas.common import CamelModel


class DishOut(CamelModel):
    """菜品输出"""

    id: int
    name: str
    category: str | None = None
    image_url: str | None = None


class DishIn(CamelModel):
    """菜品入参"""

    name: str = Field(min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=30)
    image_url: str | None = Field(default=None, max_length=500)


class MealMenuOut(CamelModel):
    """某餐次菜单输出"""

    menu_id: int
    dishes: list[DishOut] = Field(default_factory=list)
    reserved: bool = False
    deadline: datetime
    deadline_passed: bool = False


class MenuDayOut(CamelModel):
    """周菜单中的一天"""

    date: date
    weekday: int
    meals: dict[str, MealMenuOut | None] = Field(default_factory=dict)


class WeeklyMenuOut(CamelModel):
    """按周查询菜单响应（用起始日期标识一周，不使用周序号）"""

    start_date: date
    days: list[MenuDayOut] = Field(default_factory=list)


class NextDayMenuOut(CamelModel):
    """次日菜单响应"""

    date: date
    weekday: int
    meals: dict[str, MealMenuOut | None] = Field(default_factory=dict)


class ReservationIn(CamelModel):
    """预约 / 取消预约入参"""

    menu_id: int
    action: str = Field(pattern='^(book|cancel)$')


class BatchReservationIn(CamelModel):
    """批量预约入参"""

    menu_ids: list[int] = Field(min_length=1)


class ReservationRecordOut(CamelModel):
    """我的预约记录"""

    id: int
    date: date
    meal_type: str
    dishes: list[str] = Field(default_factory=list)
    status: str
    created_at: datetime


class BatchFailedOut(CamelModel):
    """批量预约失败项"""

    menu_id: int
    code: int


class BatchReservationOut(CamelModel):
    """批量预约结果"""

    success: list[int] = Field(default_factory=list)
    failed: list[BatchFailedOut] = Field(default_factory=list)


class SettingOut(CamelModel):
    """系统设置项"""

    key: str
    value: str


class SettingIn(CamelModel):
    """系统设置更新项"""

    key: str
    value: str


class DailyMenuIn(CamelModel):
    """设置某日某餐菜单入参"""

    date: date
    meal_type: str = Field(pattern='^(breakfast|lunch|dinner)$')
    dish_ids: list[int] = Field(default_factory=list)


class FeedbackIn(CamelModel):
    """提交食堂意见反馈"""

    content: str = Field(min_length=1, max_length=500)


class FeedbackOut(CamelModel):
    """反馈记录（匿名：不含提交人信息）"""

    id: int
    content: str
    status: str
    created_at: datetime


class FeedbackStatusIn(CamelModel):
    """更新反馈状态入参"""

    status: str = Field(pattern='^(pending|read|resolved)$')


class RatingIn(CamelModel):
    """提交餐次评价（支持半星，0.5–5）"""

    menu_id: int
    rating: float = Field(ge=0.5, le=5)
    reason: str | None = Field(default=None, max_length=500)


class RateableMealOut(CamelModel):
    """可评价的餐次"""

    menu_id: int
    date: date
    meal_type: str


class RatingMealOut(CamelModel):
    """评价总览中的某一餐"""

    menu_id: int
    dishes: list[str] = Field(default_factory=list)
    finished: bool = False
    rated: bool = False
    rating: float | None = None
    reason: str | None = None


class RatingDayOut(CamelModel):
    """评价总览中的一天"""

    date: date
    weekday: int
    meals: dict[str, RatingMealOut | None] = Field(default_factory=dict)


class RatingReasonOut(CamelModel):
    """低分评价原因（后台统计用，不含员工身份）"""

    rating: float
    reason: str


class RatingStatOut(CamelModel):
    """某一餐次的评价统计"""

    menu_id: int
    date: date
    meal_type: str
    dishes: list[str] = Field(default_factory=list)
    rating_count: int = 0
    average_rating: float | None = None
    low_score_count: int = 0
    reasons: list[RatingReasonOut] = Field(default_factory=list)


class VoteIn(CamelModel):
    """提交某一周的菜品投票（覆盖该周已有投票）"""

    start_date: date
    dish_ids: list[int] = Field(default_factory=list)

    @field_validator('start_date')
    @classmethod
    def normalize_to_monday(cls, value: date) -> date:
        """允许传该周任意一天，服务层统一归一到周一"""
        return value - timedelta(days=value.weekday())


class VoteRecordOut(CamelModel):
    """我的投票记录（按周）"""

    week_start: date
    dish_ids: list[int] = Field(default_factory=list)
    dishes: list[str] = Field(default_factory=list)


class VoteBoardMealOut(CamelModel):
    """投票面板中的某一餐"""

    finished: bool = False
    dishes: list[DishOut] = Field(default_factory=list)


class VoteBoardDayOut(CamelModel):
    """投票面板中的一天"""

    date: date
    weekday: int
    voted_dish_ids: list[int] = Field(default_factory=list)
    meals: dict[str, VoteBoardMealOut | None] = Field(default_factory=dict)


class WishIn(CamelModel):
    """提交心愿菜单"""

    dish_name: str = Field(min_length=1, max_length=100)
    reason: str | None = Field(default=None, max_length=500)


class WishOut(CamelModel):
    """心愿菜单记录"""

    id: int
    dish_name: str
    reason: str | None = None
    status: str
    created_at: datetime


class WishStatusIn(CamelModel):
    """更新心愿状态入参"""

    status: str = Field(pattern='^(pending|read|adopted|rejected)$')

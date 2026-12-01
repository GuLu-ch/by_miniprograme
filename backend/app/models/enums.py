"""
enums.py —— 枚举常量
与 doc/数据库设计.md 第 6 节保持一致。
"""


class UserRole:
    """用户角色"""

    ADMIN = 'admin'
    STAFF = 'staff'
    CHEF = 'chef'


class MealType:
    """餐次"""

    BREAKFAST = 'breakfast'
    LUNCH = 'lunch'
    DINNER = 'dinner'

    ALL = (BREAKFAST, LUNCH, DINNER)


class Gender:
    """性别"""

    MALE = 'male'
    FEMALE = 'female'


class TaskType:
    """季度任务类型"""

    LOCATION = 'location'
    SPORT = 'sport'
    ART = 'art'


class ReviewStatus:
    """审核状态"""

    PENDING = 'pending'
    APPROVED = 'approved'
    REJECTED = 'rejected'


class ReservationStatus:
    """预约状态"""

    BOOKED = 'booked'
    CANCELLED = 'cancelled'


class FeedbackStatus:
    """反馈状态"""

    PENDING = 'pending'
    READ = 'read'
    RESOLVED = 'resolved'


class WishStatus:
    """心愿菜单状态"""

    PENDING = 'pending'
    READ = 'read'
    ADOPTED = 'adopted'
    REJECTED = 'rejected'


class TimeSlot:
    """时间段"""

    MORNING = 'morning'
    AFTERNOON = 'afternoon'
    EVENING = 'evening'

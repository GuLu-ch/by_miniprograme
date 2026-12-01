"""
models/__init__.py —— 统一导出所有模型
确保 Base.metadata 在 create_all 前已注册全部表。
"""

from app.models.canteen import (
    CanteenFeedback,
    Dish,
    DishVote,
    MealMenu,
    MealRating,
    MealReservation,
    MenuItem,
    WishMenu,
)
from app.models.checkin import (
    Certificate,
    ExerciseCheckin,
    ExerciseTask,
    LeaveApplication,
    QuarterlyTask,
    SportType,
    TaskCheckin,
    TaskDepartment,
)
from app.models.system import DEFAULT_SETTINGS, SystemSetting, UploadedFile
from app.models.user import Department, TastePreference, User, user_departments

__all__ = [
    'CanteenFeedback',
    'Certificate',
    'DEFAULT_SETTINGS',
    'Department',
    'Dish',
    'DishVote',
    'ExerciseCheckin',
    'ExerciseTask',
    'LeaveApplication',
    'MealMenu',
    'MealRating',
    'MealReservation',
    'MenuItem',
    'QuarterlyTask',
    'SportType',
    'SystemSetting',
    'TaskCheckin',
    'TaskDepartment',
    'TastePreference',
    'UploadedFile',
    'User',
    'WishMenu',
    'user_departments',
]

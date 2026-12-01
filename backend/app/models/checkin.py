"""
checkin.py —— 打卡模块模型
运动任务、任务-部门关联、运动打卡、请假、季度任务、任务打卡、证书。
"""

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import ReviewStatus
from app.utils.date_utils import now_cn


class SportType(Base):
    """运动项目（后台可增删改，小程序打卡时选择）"""

    __tablename__ = 'sport_types'

    id = Column(Integer, primary_key=True)
    name = Column(String(30), unique=True, nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class ExerciseTask(Base):
    """每周运动任务（按部门发布）"""
    __tablename__ = 'exercise_tasks'

    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    # ISO 周标识，如 2026-W49
    week_key = Column(String(10), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    target_value = Column(Integer)
    is_active = Column(Boolean, nullable=False, default=True)


class QuarterlyTask(Base):
    """季度任务（后台每月发布，按部门）"""

    __tablename__ = 'quarterly_tasks'

    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    # location / sport / art
    task_type = Column(String(10), nullable=False)
    # 发布月份，如 2026-11
    month = Column(String(7), nullable=False)
    description = Column(Text)
    target_value = Column(Integer)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)


class TaskDepartment(Base):
    """任务-部门关联（多态：exercise / quarterly 共用）"""

    __tablename__ = 'task_departments'

    id = Column(Integer, primary_key=True)
    # exercise / quarterly
    task_type = Column(String(10), nullable=False)
    task_id = Column(Integer, nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id'), nullable=False)


class ExerciseCheckin(Base):
    """运动打卡"""

    __tablename__ = 'exercise_checkins'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    # 可空：允许不挂任务的自由打卡
    exercise_task_id = Column(Integer, ForeignKey('exercise_tasks.id'))
    sport_type = Column(String(30), nullable=False)
    checkin_date = Column(Date, nullable=False)
    # 运动时段：开始/结束小时（整数，0–24）
    start_hour = Column(Integer, nullable=False)
    end_hour = Column(Integer, nullable=False)
    calories = Column(Integer)
    # 公里数 ×10 存储，避免浮点
    distance_km = Column(Integer)
    # 兼容旧字段：始终写入第一张图
    image_url = Column(String(500))
    # 多张图片，逗号分隔
    image_urls = Column(Text, nullable=False, default='')
    status = Column(String(10), nullable=False, default=ReviewStatus.PENDING)
    reject_reason = Column(String(200))
    reviewed_by = Column(Integer, ForeignKey('users.id'))
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class LeaveApplication(Base):
    """请假（女性员工每月一周，按请假起始日期所在周的周一归属月份）"""

    __tablename__ = 'leave_applications'
    __table_args__ = (UniqueConstraint('user_id', 'month', name='uq_leave_user_month'),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    # 归属月份 = 该周周一的 YYYY-MM
    month = Column(String(7), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(10), nullable=False, default=ReviewStatus.PENDING)
    reject_reason = Column(String(200))
    reviewed_by = Column(Integer, ForeignKey('users.id'))
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class TaskCheckin(Base):
    """季度任务打卡"""

    __tablename__ = 'task_checkins'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    quarterly_task_id = Column(Integer, ForeignKey('quarterly_tasks.id'), nullable=False)
    image_url = Column(String(500))
    image_urls = Column(Text, nullable=False, default='')
    remark = Column(String(200))
    status = Column(String(10), nullable=False, default=ReviewStatus.PENDING)
    reject_reason = Column(String(200))
    reviewed_by = Column(Integer, ForeignKey('users.id'))
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=now_cn)

    task = relationship('QuarterlyTask', lazy='selectin')


class Certificate(Base):
    """从业证书"""

    __tablename__ = 'certificates'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    certificate_name = Column(String(100), nullable=False)
    image_url = Column(String(500))
    image_urls = Column(Text, nullable=False, default='')
    issued_date = Column(Date)
    issuer = Column(String(100))
    status = Column(String(10), nullable=False, default=ReviewStatus.PENDING)
    reject_reason = Column(String(200))
    reviewed_by = Column(Integer, ForeignKey('users.id'))
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=now_cn)

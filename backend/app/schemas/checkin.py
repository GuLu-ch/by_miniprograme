"""
checkin.py —— 打卡模块 Schema
"""

from datetime import date, datetime

from pydantic import Field, field_validator, model_validator

from app.schemas.common import CamelModel


# ===== 运动项目 =====

class SportTypeIn(CamelModel):
    """新增/修改运动项目"""

    name: str = Field(min_length=1, max_length=30)
    sort_order: int = Field(default=0, ge=0, le=999)


class SportTypeOut(CamelModel):
    """运动项目输出"""

    id: int
    name: str
    sort_order: int


# ===== 运动任务 =====

class ExerciseTaskIn(CamelModel):
    """新增/修改运动任务"""

    title: str = Field(min_length=1, max_length=100)
    start_date: date
    end_date: date
    target_value: int | None = Field(default=None, ge=1)
    department_ids: list[int] = Field(default_factory=list)

    @model_validator(mode='after')
    def validate_date_range(self) -> 'ExerciseTaskIn':
        """任务结束日期不能早于开始日期"""
        if self.end_date < self.start_date:
            raise ValueError('结束日期不能早于开始日期')
        return self


class ExerciseTaskOut(CamelModel):
    """运动任务输出"""

    id: int
    title: str
    start_date: date
    end_date: date
    target_value: int | None = None
    department_ids: list[int] = Field(default_factory=list)
    # 当前用户在该任务下的进度：已提交、待审核、通过、驳回分开展示
    submitted_count: int = 0
    pending_count: int = 0
    approved_count: int = 0
    rejected_count: int = 0


# ===== 运动打卡 =====

class ExerciseCheckinIn(CamelModel):
    """提交运动打卡"""

    exercise_task_id: int | None = None
    sport_type: str = Field(min_length=1, max_length=30)
    checkin_date: date
    start_hour: int = Field(ge=0, le=23, description='开始小时，0–23')
    end_hour: int = Field(ge=1, le=24, description='结束小时，1–24')
    calories: int | None = Field(default=None, ge=0, le=10000)
    distance_km: float | None = Field(default=None, ge=0, le=1000)
    image_urls: list[str] = Field(min_length=1, max_length=9, description='打卡图片，1–9 张')

    @field_validator('image_urls')
    @classmethod
    def validate_images(cls, values: list[str]) -> list[str]:
        """图片地址不能为空或重复"""
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError('图片地址不能为空')
        if len(set(cleaned)) != len(cleaned):
            raise ValueError('图片地址不能重复')
        return cleaned


class ExerciseCheckinOut(CamelModel):
    """运动打卡输出"""

    id: int
    sport_type: str
    checkin_date: date
    start_hour: int
    end_hour: int
    calories: int | None = None
    distance_km: float | None = None
    image_urls: list[str] = Field(default_factory=list)
    status: str
    reject_reason: str | None = None
    task_title: str | None = None
    user_name: str | None = None
    created_at: datetime


# ===== 请假 =====

class LeaveIn(CamelModel):
    """提交请假"""

    start_date: date
    end_date: date


class LeaveOut(CamelModel):
    """请假输出"""

    id: int
    month: str
    start_date: date
    end_date: date
    status: str
    reject_reason: str | None = None
    user_name: str | None = None
    created_at: datetime


# ===== 季度任务 =====

class QuarterlyTaskIn(CamelModel):
    """新增/修改季度任务"""

    title: str = Field(min_length=1, max_length=100)
    task_type: str = Field(pattern='^(location|sport|art)$')
    month: str = Field(pattern=r'^\d{4}-\d{2}$')
    description: str | None = Field(default=None, max_length=500)
    target_value: int | None = Field(default=None, ge=1)
    start_date: date
    end_date: date
    department_ids: list[int] = Field(default_factory=list)

    @field_validator('month')
    @classmethod
    def validate_month(cls, value: str) -> str:
        """校验真实存在的自然月，拒绝 2026-99 这类值"""
        try:
            datetime.strptime(value, '%Y-%m')
        except ValueError as exc:
            raise ValueError('月份格式应为 YYYY-MM') from exc
        return value

    @model_validator(mode='after')
    def validate_date_range(self) -> 'QuarterlyTaskIn':
        """任务结束日期不能早于开始日期"""
        if self.end_date < self.start_date:
            raise ValueError('结束日期不能早于开始日期')
        return self


class QuarterlyTaskOut(CamelModel):
    """季度任务输出"""

    id: int
    title: str
    task_type: str
    month: str
    description: str | None = None
    target_value: int | None = None
    start_date: date
    end_date: date
    department_ids: list[int] = Field(default_factory=list)


# ===== 任务打卡 =====

class TaskCheckinIn(CamelModel):
    """提交季度任务打卡"""

    quarterly_task_id: int
    image_urls: list[str] = Field(min_length=1, max_length=9, description='打卡图片，1–9 张')
    remark: str | None = Field(default=None, max_length=200)

    @field_validator('image_urls')
    @classmethod
    def validate_images(cls, values: list[str]) -> list[str]:
        """图片地址不能为空或重复"""
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError('图片地址不能为空')
        if len(set(cleaned)) != len(cleaned):
            raise ValueError('图片地址不能重复')
        return cleaned


class TaskCheckinOut(CamelModel):
    """任务打卡输出"""

    id: int
    task_id: int
    task_title: str
    task_type: str
    image_urls: list[str] = Field(default_factory=list)
    remark: str | None = None
    status: str
    reject_reason: str | None = None
    user_name: str | None = None
    created_at: datetime


# ===== 证书 =====

class CertificateIn(CamelModel):
    """提交证书"""

    certificate_name: str = Field(min_length=1, max_length=100)
    image_urls: list[str] = Field(min_length=1, max_length=9, description='证书图片，1–9 张')
    issued_date: date | None = None
    issuer: str | None = Field(default=None, max_length=100)

    @field_validator('image_urls')
    @classmethod
    def validate_images(cls, values: list[str]) -> list[str]:
        """图片地址不能为空或重复"""
        cleaned = [value.strip() for value in values]
        if any(not value for value in cleaned):
            raise ValueError('图片地址不能为空')
        if len(set(cleaned)) != len(cleaned):
            raise ValueError('图片地址不能重复')
        return cleaned


class CertificateOut(CamelModel):
    """证书输出"""

    id: int
    certificate_name: str
    image_urls: list[str] = Field(default_factory=list)
    issued_date: date | None = None
    issuer: str | None = None
    status: str
    reject_reason: str | None = None
    user_name: str | None = None
    created_at: datetime


# ===== 审核 =====

class ReviewIn(CamelModel):
    """审核入参"""

    status: str = Field(pattern='^(approved|rejected)$')
    reject_reason: str | None = Field(default=None, max_length=200)

    @model_validator(mode='after')
    def validate_reject_reason(self) -> 'ReviewIn':
        """驳回时必须填写具体原因"""
        if self.status == 'rejected' and not self.reject_reason:
            raise ValueError('驳回时必须填写原因')
        return self

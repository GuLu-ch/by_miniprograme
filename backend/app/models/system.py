"""
system.py —— 系统设置模型
键值对存储，预置键见 doc/数据库设计.md 第 5.1 节。
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from app.core.database import Base
from app.utils.date_utils import now_cn

# 预置设置项：key -> 默认值（说明见 doc/数据库设计.md 第 5.1 节）
DEFAULT_SETTINGS: dict[str, str] = {
    'reservation_deadline_time': '20:00',
    'meal_time_breakfast': '07:00-09:00',
    'meal_time_lunch': '11:30-13:30',
    'meal_time_dinner': '17:30-19:30',
}


class SystemSetting(Base):
    """系统设置（键值对）"""

    __tablename__ = 'system_settings'

    id = Column(Integer, primary_key=True)
    key = Column(String(50), unique=True, nullable=False)
    value = Column(String(500), nullable=False)
    updated_at = Column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)


class UploadedFile(Base):
    """上传文件归属记录，用于禁止提交不属于当前用户的图片地址。"""

    __tablename__ = 'uploaded_files'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    filename = Column(String(80), unique=True, nullable=False)
    created_at = Column(DateTime, nullable=False, default=now_cn)

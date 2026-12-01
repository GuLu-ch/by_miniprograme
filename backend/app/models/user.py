"""
user.py —— 用户与部门模型
需求「具体细节 1」：所有用户在同一张表，用 role 区分管理员、员工、厨师；员工可属于多个部门。
"""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import UserRole
from app.utils.date_utils import now_cn

# 用户-部门 多对多关联表
user_departments = Table(
    'user_departments',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('department_id', Integer, ForeignKey('departments.id'), primary_key=True),
)


class Department(Base):
    """部门"""

    __tablename__ = 'departments'

    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    created_at = Column(DateTime, nullable=False, default=now_cn)


class User(Base):
    """用户（管理员 / 员工 / 厨师）"""

    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    role = Column(String(10), nullable=False, default=UserRole.STAFF)
    # 管理员 / 厨师后台登录密码，员工为空
    password_hash = Column(String(255))
    gender = Column(String(10))
    # 微信 openid，注册绑定后写入
    openid = Column(String(64), unique=True)
    avatar_url = Column(String(500))
    is_active = Column(Boolean, nullable=False, default=True)
    # JWT 版本号：改密、重置密码、解绑微信时递增，使旧 token 立即失效
    token_version = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=now_cn)
    updated_at = Column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)

    departments = relationship('Department', secondary=user_departments, lazy='selectin')

    def department_names(self) -> list[str]:
        """部门名称列表"""
        return [item.name for item in self.departments]


class TastePreference(Base):
    """口味偏好（一人一条，标签以逗号分隔存储）"""

    __tablename__ = 'taste_preferences'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), unique=True, nullable=False)
    # 口味偏好，如「辣,清淡」
    preference = Column(String(500))
    # 忌口，如「香菜,海鲜」
    taboo = Column(String(500))
    updated_at = Column(DateTime, nullable=False, default=now_cn, onupdate=now_cn)

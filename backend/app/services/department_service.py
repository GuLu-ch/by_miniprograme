"""
department_service.py —— 部门管理
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.checkin import TaskDepartment
from app.models.user import Department, user_departments

logger = logging.getLogger(__name__)


def list_departments(db: Session) -> list[Department]:
    """部门列表"""
    return db.query(Department).order_by(Department.id).all()


def create_department(db: Session, name: str) -> int:
    """新增部门"""
    value = name.strip()
    if not value:
        raise bad_request(2001, '部门名称不能为空')
    if db.query(Department).filter(Department.name == value).first():
        raise bad_request(2001, '部门名称已存在')
    department = Department(name=value)
    db.add(department)
    db.commit()
    db.refresh(department)
    logger.info('新增部门 id=%s name=%s', department.id, value)
    return department.id


def update_department(db: Session, department_id: int, name: str) -> None:
    """修改部门名称"""
    department = db.get(Department, department_id)
    if not department:
        raise not_found('部门不存在')
    value = name.strip()
    if not value:
        raise bad_request(2001, '部门名称不能为空')
    duplicated = (
        db.query(Department)
        .filter(Department.name == value, Department.id != department_id)
        .first()
    )
    if duplicated:
        raise bad_request(2001, '部门名称已存在')
    department.name = value
    db.commit()
    logger.info('修改部门 id=%s name=%s', department_id, value)


def delete_department(db: Session, department_id: int) -> None:
    """删除部门（有成员或任务引用时禁止删除）"""
    department = db.get(Department, department_id)
    if not department:
        raise not_found('部门不存在')

    member_count = (
        db.execute(
            user_departments.select().where(user_departments.c.department_id == department_id)
        ).fetchall()
    )
    if member_count:
        raise bad_request(2001, '该部门下还有员工，无法删除')

    task_count = (
        db.query(TaskDepartment).filter(TaskDepartment.department_id == department_id).count()
    )
    if task_count:
        raise bad_request(2001, '该部门已被任务引用，无法删除')

    db.delete(department)
    db.commit()
    logger.info('删除部门 id=%s', department_id)

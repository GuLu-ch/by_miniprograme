"""
task_scope.py —— 任务可见范围与部门关联
运动任务、季度任务都支持「按部门发布」：未配置部门的任务对所有员工可见。
"""

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.models.checkin import TaskDepartment
from app.models.enums import UserRole
from app.models.user import Department, User


def department_map(db: Session, task_type: str) -> dict[int, set[int]]:
    """任务 id -> 部门 id 集合"""
    links = db.query(TaskDepartment).filter(TaskDepartment.task_type == task_type).all()
    result: dict[int, set[int]] = {}
    for link in links:
        result.setdefault(link.task_id, set()).add(link.department_id)
    return result


def is_task_visible(db: Session, user: User, task_type: str, task_id: int) -> bool:
    """当前用户是否能看到该任务"""
    if user.role in (UserRole.ADMIN, UserRole.CHEF):
        return True
    links = (
        db.query(TaskDepartment)
        .filter(TaskDepartment.task_type == task_type, TaskDepartment.task_id == task_id)
        .all()
    )
    # 未配置部门 = 对所有人发布
    if not links:
        return True
    department_ids = {department.id for department in user.departments}
    return any(link.department_id in department_ids for link in links)


def filter_visible(db: Session, user: User, task_type: str, tasks: list) -> list:
    """批量过滤可见任务"""
    if user.role in (UserRole.ADMIN, UserRole.CHEF):
        return list(tasks)
    department_ids = {department.id for department in user.departments}
    mapping = department_map(db, task_type)
    return [
        task
        for task in tasks
        if not mapping.get(task.id) or (mapping[task.id] & department_ids)
    ]


def set_departments(db: Session, task_type: str, task_id: int, department_ids: list[int]) -> None:
    """覆盖设置任务的目标部门（空列表 = 全部部门），写入前校验部门真实存在"""
    unique_ids = list(dict.fromkeys(department_ids))
    if unique_ids:
        existing = {
            row.id
            for row in db.query(Department.id).filter(Department.id.in_(unique_ids)).all()
        }
        invalid = [item for item in unique_ids if item not in existing]
        if invalid:
            raise bad_request(2001, f'存在无效的部门 ID：{invalid[0]}')

    db.query(TaskDepartment).filter(
        TaskDepartment.task_type == task_type,
        TaskDepartment.task_id == task_id,
    ).delete()
    for department_id in unique_ids:
        db.add(TaskDepartment(task_type=task_type, task_id=task_id, department_id=department_id))

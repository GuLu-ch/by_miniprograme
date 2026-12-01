"""
quarterly_service.py —— 季度任务与任务打卡
"""

import logging

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.checkin import QuarterlyTask, TaskCheckin
from app.models.enums import ReviewStatus
from app.models.user import User
from app.schemas.checkin import QuarterlyTaskIn, QuarterlyTaskOut, TaskCheckinIn, TaskCheckinOut
from app.services import task_scope
from app.utils.date_utils import now_cn, today_cn
from app.utils.images import dump_images, load_images, validate_owned_images

logger = logging.getLogger(__name__)


def _task_out(task: QuarterlyTask, department_ids: set[int]) -> QuarterlyTaskOut:
    return QuarterlyTaskOut(
        id=task.id,
        title=task.title,
        task_type=task.task_type,
        month=task.month,
        description=task.description,
        target_value=task.target_value,
        start_date=task.start_date,
        end_date=task.end_date,
        department_ids=sorted(department_ids),
    )


def list_tasks(db: Session, user: User, month: str | None = None) -> list[QuarterlyTaskOut]:
    """季度任务列表（员工只看本部门的）"""
    query = db.query(QuarterlyTask).filter(QuarterlyTask.is_active.is_(True))
    if month:
        query = query.filter(QuarterlyTask.month == month)
    tasks = query.order_by(QuarterlyTask.month.desc(), QuarterlyTask.id).all()
    visible = task_scope.filter_visible(db, user, 'quarterly', tasks)
    mapping = task_scope.department_map(db, 'quarterly')
    return [_task_out(task, mapping.get(task.id, set())) for task in visible]


def create_task(db: Session, payload: QuarterlyTaskIn) -> None:
    """发布季度任务"""
    task = QuarterlyTask(
        title=payload.title,
        task_type=payload.task_type,
        month=payload.month,
        description=payload.description,
        target_value=payload.target_value,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    db.add(task)
    db.flush()
    task_scope.set_departments(db, 'quarterly', task.id, payload.department_ids)
    db.commit()
    logger.info('发布季度任务 task_id=%s title=%s month=%s', task.id, task.title, task.month)


def update_task(db: Session, task_id: int, payload: QuarterlyTaskIn) -> None:
    """修改季度任务"""
    task = db.get(QuarterlyTask, task_id)
    if not task:
        raise not_found('任务不存在')
    task.title = payload.title
    task.task_type = payload.task_type
    task.month = payload.month
    task.description = payload.description
    task.target_value = payload.target_value
    task.start_date = payload.start_date
    task.end_date = payload.end_date
    task_scope.set_departments(db, 'quarterly', task.id, payload.department_ids)
    db.commit()
    logger.info('修改季度任务 task_id=%s title=%s', task_id, task.title)


def delete_task(db: Session, task_id: int) -> None:
    """删除季度任务（软删除）"""
    task = db.get(QuarterlyTask, task_id)
    if not task:
        raise not_found('任务不存在')
    task.is_active = False
    db.commit()
    logger.info('删除季度任务 task_id=%s', task_id)


def _checkin_out(checkin: TaskCheckin, user_name: str | None = None) -> TaskCheckinOut:
    return TaskCheckinOut(
        id=checkin.id,
        task_id=checkin.quarterly_task_id,
        task_title=checkin.task.title if checkin.task else '',
        task_type=checkin.task.task_type if checkin.task else '',
        image_urls=load_images(checkin.image_urls, checkin.image_url),
        remark=checkin.remark,
        status=checkin.status,
        reject_reason=checkin.reject_reason,
        user_name=user_name,
        created_at=checkin.created_at,
    )


def create_checkin(db: Session, user: User, payload: TaskCheckinIn) -> None:
    """提交季度任务打卡"""
    task = db.get(QuarterlyTask, payload.quarterly_task_id)
    if not task:
        raise not_found('任务不存在')
    if not task.is_active:
        raise bad_request(2001, '该任务已停用')
    if not task_scope.is_task_visible(db, user, 'quarterly', task.id):
        raise bad_request(2010, '该任务未发布给你的部门')
    today = today_cn()
    if not (task.start_date <= today <= task.end_date):
        raise bad_request(2001, '当前日期不在任务有效期内')
    validate_owned_images(db, user, payload.image_urls)

    db.add(
        TaskCheckin(
            user_id=user.id,
            quarterly_task_id=task.id,
            image_url=payload.image_urls[0],
            image_urls=dump_images(payload.image_urls),
            remark=payload.remark,
            status=ReviewStatus.PENDING,
        )
    )
    db.commit()
    logger.info('提交任务打卡 user_id=%s task_id=%s month=%s', user.id, task.id, task.month)


def my_checkins(db: Session, user: User) -> list[TaskCheckinOut]:
    """我的任务打卡记录"""
    rows = (
        db.query(TaskCheckin)
        .filter(TaskCheckin.user_id == user.id)
        .order_by(TaskCheckin.created_at.desc())
        .all()
    )
    return [_checkin_out(row) for row in rows]


def list_for_review(
    db: Session, status: str | None, page: int, page_size: int
) -> tuple[int, list[TaskCheckinOut]]:
    """后台任务打卡审核列表"""
    query = db.query(TaskCheckin, User.name).join(User, TaskCheckin.user_id == User.id)
    if status:
        query = query.filter(TaskCheckin.status == status)
    query = query.order_by(TaskCheckin.created_at.desc())
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return total, [_checkin_out(checkin, name) for checkin, name in rows]


def review_checkin(
    db: Session,
    checkin_id: int,
    status: str,
    reject_reason: str | None,
    reviewer_id: int,
) -> None:
    """审核任务打卡；已审核记录不允许重复覆盖"""
    checkin = db.get(TaskCheckin, checkin_id)
    if not checkin:
        raise not_found('打卡记录不存在')
    if checkin.status != ReviewStatus.PENDING:
        raise bad_request(2001, '该打卡记录已审核，不能重复审核')
    checkin.status = status
    checkin.reject_reason = reject_reason if status == ReviewStatus.REJECTED else None
    checkin.reviewed_by = reviewer_id
    checkin.reviewed_at = now_cn()
    logger.info('审核任务打卡 id=%s status=%s reviewer=%s', checkin_id, status, reviewer_id)
    db.commit()

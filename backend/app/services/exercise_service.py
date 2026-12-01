"""
exercise_service.py —— 运动任务、运动打卡、请假
"""

import logging
from datetime import date

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.checkin import ExerciseCheckin, ExerciseTask, LeaveApplication
from app.models.enums import Gender, ReviewStatus
from app.models.user import User
from app.schemas.checkin import (
    ExerciseCheckinIn,
    ExerciseCheckinOut,
    ExerciseTaskIn,
    ExerciseTaskOut,
    LeaveIn,
    LeaveOut,
)
from app.services import sport_service, task_scope
from app.utils.date_utils import monday_of, now_cn, today_cn, week_key_of
from app.utils.images import dump_images, load_images, validate_owned_images

logger = logging.getLogger(__name__)


def _task_out(
    task: ExerciseTask,
    department_ids: set[int],
    submitted_count: int = 0,
    pending_count: int = 0,
    approved_count: int = 0,
    rejected_count: int = 0,
) -> ExerciseTaskOut:
    return ExerciseTaskOut(
        id=task.id,
        title=task.title,
        start_date=task.start_date,
        end_date=task.end_date,
        target_value=task.target_value,
        department_ids=sorted(department_ids),
        submitted_count=submitted_count,
        pending_count=pending_count,
        approved_count=approved_count,
        rejected_count=rejected_count,
    )


# ===== 运动任务 =====

def list_tasks(db: Session, user: User, start_date: date | None = None) -> list[ExerciseTaskOut]:
    """运动任务列表（员工只看本部门的）；start_date 用于筛选某一周"""
    query = db.query(ExerciseTask).filter(ExerciseTask.is_active.is_(True))
    if start_date:
        query = query.filter(ExerciseTask.week_key == week_key_of(start_date))
    tasks = query.order_by(ExerciseTask.start_date.desc()).all()
    visible = task_scope.filter_visible(db, user, 'exercise', tasks)
    mapping = task_scope.department_map(db, 'exercise')

    # 统计当前用户在每个任务下的提交数与审核通过数，避免前端用最近记录自行推算
    task_ids = [task.id for task in visible]
    status_counts: dict[int, dict[str, int]] = {}
    if task_ids:
        rows = (
            db.query(
                ExerciseCheckin.exercise_task_id,
                ExerciseCheckin.status,
                func.count(ExerciseCheckin.id),
            )
            .filter(
                ExerciseCheckin.user_id == user.id,
                ExerciseCheckin.exercise_task_id.in_(task_ids),
            )
            .group_by(ExerciseCheckin.exercise_task_id, ExerciseCheckin.status)
            .all()
        )
        for task_id, status, count in rows:
            status_counts.setdefault(task_id, {})[status] = count

    result: list[ExerciseTaskOut] = []
    for task in visible:
        counts = status_counts.get(task.id, {})
        pending = counts.get(ReviewStatus.PENDING, 0)
        approved = counts.get(ReviewStatus.APPROVED, 0)
        rejected = counts.get(ReviewStatus.REJECTED, 0)
        result.append(
            _task_out(
                task,
                mapping.get(task.id, set()),
                submitted_count=pending + approved + rejected,
                pending_count=pending,
                approved_count=approved,
                rejected_count=rejected,
            )
        )
    return result


def create_task(db: Session, payload: ExerciseTaskIn) -> None:
    """发布运动任务"""
    task = ExerciseTask(
        title=payload.title,
        week_key=week_key_of(payload.start_date),
        start_date=payload.start_date,
        end_date=payload.end_date,
        target_value=payload.target_value,
    )
    db.add(task)
    db.flush()
    task_scope.set_departments(db, 'exercise', task.id, payload.department_ids)
    db.commit()
    logger.info('发布运动任务 task_id=%s title=%s', task.id, task.title)


def update_task(db: Session, task_id: int, payload: ExerciseTaskIn) -> None:
    """修改运动任务"""
    task = db.get(ExerciseTask, task_id)
    if not task:
        raise not_found('任务不存在')
    task.title = payload.title
    task.week_key = week_key_of(payload.start_date)
    task.start_date = payload.start_date
    task.end_date = payload.end_date
    task.target_value = payload.target_value
    task_scope.set_departments(db, 'exercise', task.id, payload.department_ids)
    db.commit()
    logger.info('修改运动任务 task_id=%s title=%s', task_id, task.title)


def delete_task(db: Session, task_id: int) -> None:
    """删除运动任务（软删除）"""
    task = db.get(ExerciseTask, task_id)
    if not task:
        raise not_found('任务不存在')
    task.is_active = False
    db.commit()
    logger.info('删除运动任务 task_id=%s', task_id)


# ===== 运动打卡 =====

def _checkin_out(
    checkin: ExerciseCheckin,
    task_title: str | None,
    user_name: str | None = None,
) -> ExerciseCheckinOut:
    return ExerciseCheckinOut(
        id=checkin.id,
        sport_type=checkin.sport_type,
        checkin_date=checkin.checkin_date,
        start_hour=checkin.start_hour,
        end_hour=checkin.end_hour,
        calories=checkin.calories,
        distance_km=round(checkin.distance_km / 10, 1) if checkin.distance_km is not None else None,
        image_urls=load_images(checkin.image_urls, checkin.image_url),
        status=checkin.status,
        reject_reason=checkin.reject_reason,
        task_title=task_title,
        user_name=user_name,
        created_at=checkin.created_at,
    )


def create_checkin(db: Session, user: User, payload: ExerciseCheckinIn) -> int:
    """提交运动打卡"""
    if payload.end_hour <= payload.start_hour:
        raise bad_request(2001, '结束时间必须晚于开始时间')
    if payload.checkin_date > today_cn():
        raise bad_request(2001, '不能提交未来日期的运动打卡')
    # 必须至少填写一项有效运动量（前端校验之外的服务端兜底）
    if not (payload.calories and payload.calories > 0) and not (
        payload.distance_km and payload.distance_km > 0
    ):
        raise bad_request(2001, '卡路里和运动里程至少填写一项，且必须大于 0')

    # 运动项目必须来自后台维护的列表
    if not sport_service.exists_active(db, payload.sport_type):
        raise bad_request(2001, '请选择有效的运动项目')
    validate_owned_images(db, user, payload.image_urls)

    if payload.exercise_task_id is not None:
        task = db.get(ExerciseTask, payload.exercise_task_id)
        if not task:
            raise not_found('运动任务不存在')
        if not task.is_active:
            raise bad_request(2001, '该运动任务已停用')
        if not task_scope.is_task_visible(db, user, 'exercise', task.id):
            raise bad_request(2010, '该任务未发布给你的部门')
        if not (task.start_date <= payload.checkin_date <= task.end_date):
            raise bad_request(2001, '打卡日期不在任务有效期内')

    checkin = ExerciseCheckin(
        user_id=user.id,
        exercise_task_id=payload.exercise_task_id,
        sport_type=payload.sport_type,
        checkin_date=payload.checkin_date,
        start_hour=payload.start_hour,
        end_hour=payload.end_hour,
        calories=payload.calories,
        # 公里数 ×10 存整数
        distance_km=int(round(payload.distance_km * 10)) if payload.distance_km is not None else None,
        image_url=payload.image_urls[0],
        image_urls=dump_images(payload.image_urls),
        status=ReviewStatus.PENDING,
    )
    db.add(checkin)
    db.commit()
    db.refresh(checkin)
    logger.info(
        '提交运动打卡 user_id=%s checkin_id=%s task_id=%s sport=%s',
        user.id,
        checkin.id,
        payload.exercise_task_id,
        payload.sport_type,
    )
    return checkin.id


def my_checkins(db: Session, user: User, page: int, page_size: int) -> tuple[int, list[ExerciseCheckinOut]]:
    """我的运动打卡记录"""
    query = (
        db.query(ExerciseCheckin)
        .filter(ExerciseCheckin.user_id == user.id)
        .order_by(ExerciseCheckin.created_at.desc())
    )
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    titles = {
        task.id: task.title
        for task in db.query(ExerciseTask).filter(
            ExerciseTask.id.in_([row.exercise_task_id for row in rows if row.exercise_task_id])
        ).all()
    }
    return total, [_checkin_out(row, titles.get(row.exercise_task_id)) for row in rows]


def list_for_review(
    db: Session, status: str | None, page: int, page_size: int
) -> tuple[int, list[ExerciseCheckinOut]]:
    """后台运动打卡审核列表（包含提交人姓名，便于管理员识别）"""
    query = (
        db.query(ExerciseCheckin, User.name)
        .join(User, ExerciseCheckin.user_id == User.id)
        .order_by(ExerciseCheckin.created_at.desc())
    )
    if status:
        query = query.filter(ExerciseCheckin.status == status)
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    titles = {
        task.id: task.title
        for task in db.query(ExerciseTask).filter(
            ExerciseTask.id.in_([row.exercise_task_id for row, _name in rows if row.exercise_task_id])
        ).all()
    }
    return total, [
        _checkin_out(row, titles.get(row.exercise_task_id), name) for row, name in rows
    ]


def review_checkin(
    db: Session,
    checkin_id: int,
    status: str,
    reject_reason: str | None,
    reviewer_id: int,
) -> None:
    """审核运动打卡；已审核记录不允许重复覆盖"""
    checkin = db.get(ExerciseCheckin, checkin_id)
    if not checkin:
        raise not_found('打卡记录不存在')
    if checkin.status != ReviewStatus.PENDING:
        raise bad_request(2001, '该打卡记录已审核，不能重复审核')
    checkin.status = status
    checkin.reject_reason = reject_reason if status == ReviewStatus.REJECTED else None
    checkin.reviewed_by = reviewer_id
    checkin.reviewed_at = now_cn()
    logger.info('审核运动打卡 id=%s status=%s reviewer=%s', checkin_id, status, reviewer_id)
    db.commit()


# ===== 请假 =====

def _leave_out(leave: LeaveApplication, user_name: str | None = None) -> LeaveOut:
    return LeaveOut(
        id=leave.id,
        month=leave.month,
        start_date=leave.start_date,
        end_date=leave.end_date,
        status=leave.status,
        reject_reason=leave.reject_reason,
        user_name=user_name,
        created_at=leave.created_at,
    )


def create_leave(db: Session, user: User, payload: LeaveIn) -> None:
    """提交请假（仅女性员工，每月一次，最长 7 天）。

    归属月份按请假起始日期所在周的周一计算，而不是按跨月的某一天计算。
    例如 2026-02-01（周日）所在周从 2026-01-26 开始，本次请假计入 1 月。
    """
    if user.gender != Gender.FEMALE:
        raise bad_request(2008, '仅女性员工可申请运动请假')
    if payload.end_date < payload.start_date:
        raise bad_request(2001, '结束日期不能早于开始日期')
    if (payload.end_date - payload.start_date).days + 1 > 7:
        raise bad_request(2001, '每次请假最长为一周')
    if payload.start_date > today_cn():
        raise bad_request(2001, '请假开始日期不能晚于今天')

    month = monday_of(payload.start_date).strftime('%Y-%m')
    exists = (
        db.query(LeaveApplication)
        .filter(LeaveApplication.user_id == user.id, LeaveApplication.month == month)
        .first()
    )
    if exists:
        raise bad_request(2009, '该周所属月份已提交过请假')

    db.add(
        LeaveApplication(
            user_id=user.id,
            month=month,
            start_date=payload.start_date,
            end_date=payload.end_date,
            status=ReviewStatus.PENDING,
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise bad_request(2009, '该周所属月份已提交过请假') from exc
    logger.info(
        '提交运动请假 user_id=%s month=%s %s~%s',
        user.id,
        month,
        payload.start_date,
        payload.end_date,
    )


def my_leaves(db: Session, user: User) -> list[LeaveOut]:
    """我的请假记录"""
    rows = (
        db.query(LeaveApplication)
        .filter(LeaveApplication.user_id == user.id)
        .order_by(LeaveApplication.created_at.desc())
        .all()
    )
    return [_leave_out(row) for row in rows]


def list_leaves(db: Session, status: str | None, page: int, page_size: int) -> tuple[int, list[LeaveOut]]:
    """后台请假列表"""
    query = db.query(LeaveApplication, User.name).join(User, LeaveApplication.user_id == User.id)
    if status:
        query = query.filter(LeaveApplication.status == status)
    query = query.order_by(LeaveApplication.created_at.desc())
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return total, [_leave_out(leave, name) for leave, name in rows]


def review_leave(
    db: Session,
    leave_id: int,
    status: str,
    reject_reason: str | None,
    reviewer_id: int,
) -> None:
    """审核请假；保存驳回原因与审核人，已审核记录不可重复覆盖"""
    leave = db.get(LeaveApplication, leave_id)
    if not leave:
        raise not_found('请假记录不存在')
    if leave.status != ReviewStatus.PENDING:
        raise bad_request(2001, '该请假记录已审核，不能重复审核')
    leave.status = status
    leave.reject_reason = reject_reason if status == ReviewStatus.REJECTED else None
    leave.reviewed_by = reviewer_id
    leave.reviewed_at = now_cn()
    db.commit()
    logger.info('审核运动请假 leave_id=%s status=%s reviewer=%s', leave_id, status, reviewer_id)

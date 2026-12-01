"""
reservation_service.py —— 就餐预约
"""

import logging
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.core.exceptions import ApiException, bad_request, not_found
from app.models.canteen import MealMenu, MealReservation
from app.models.enums import MealType, ReservationStatus
from app.models.user import User
from app.schemas.canteen import BatchFailedOut, BatchReservationOut, ReservationRecordOut
from app.services.settings_service import get_deadline_time
from app.utils.date_utils import deadline_of, now_cn

logger = logging.getLogger(__name__)


def _check_bookable(db: Session, menu: MealMenu) -> None:
    """校验是否可预约：有菜品且未过截止时间（仅预约 booking 需要）"""
    if not menu.items:
        raise bad_request(2001, '该餐次暂无菜单')
    deadline = deadline_of(menu.menu_date, get_deadline_time(db))
    if now_cn() > deadline:
        raise bad_request(2005, '已过预约截止时间')


def _check_cancellable(db: Session, menu: MealMenu) -> None:
    """校验是否可取消：截止时间后不允许再取消（避免影响备餐）"""
    deadline = deadline_of(menu.menu_date, get_deadline_time(db))
    if now_cn() > deadline:
        raise bad_request(2005, '已过预约截止时间，无法取消')


def reserve(db: Session, user: User, menu_id: int, action: str) -> None:
    """预约或取消预约"""
    menu = db.get(MealMenu, menu_id)
    if not menu:
        raise not_found('餐次不存在')

    if action == 'book':
        _check_bookable(db, menu)
        # SQLite 原子 upsert：并发双击也不会返回 500，最终状态均为 booked
        statement = (
            sqlite_insert(MealReservation)
            .values(
                user_id=user.id,
                meal_menu_id=menu_id,
                status=ReservationStatus.BOOKED,
            )
            .on_conflict_do_update(
                index_elements=['user_id', 'meal_menu_id'],
                set_={'status': ReservationStatus.BOOKED},
            )
        )
        db.execute(statement)
    else:
        _check_cancellable(db, menu)
        record = (
            db.query(MealReservation)
            .filter(MealReservation.user_id == user.id, MealReservation.meal_menu_id == menu_id)
            .first()
        )
        if record:
            record.status = ReservationStatus.CANCELLED

    db.commit()
    logger.info('预约变更 user_id=%s menu_id=%s action=%s', user.id, menu_id, action)


def reserve_batch(db: Session, user: User, menu_ids: list[int]) -> BatchReservationOut:
    """批量预约：逐个校验，返回成功与失败列表"""
    success: list[int] = []
    failed: list[BatchFailedOut] = []
    for menu_id in menu_ids:
        try:
            reserve(db, user, menu_id, 'book')
            success.append(menu_id)
        except ApiException as exc:
            # 仅收集业务失败；数据库等系统异常必须向上抛出，不能伪装成预约失败
            failed.append(BatchFailedOut(menu_id=menu_id, code=exc.code))
    return BatchReservationOut(success=success, failed=failed)


def my_reservations(db: Session, user: User, page: int, page_size: int) -> tuple[int, list[ReservationRecordOut]]:
    """我的预约记录，按就餐日期倒序"""
    query = (
        db.query(MealReservation)
        .join(MealMenu, MealReservation.meal_menu_id == MealMenu.id)
        .filter(MealReservation.user_id == user.id)
        .order_by(MealMenu.menu_date.desc(), MealMenu.meal_type)
    )
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()

    items: list[ReservationRecordOut] = []
    for row in rows:
        menu = db.get(MealMenu, row.meal_menu_id)
        if not menu:
            continue
        items.append(
            ReservationRecordOut(
                id=row.id,
                date=menu.menu_date,
                meal_type=menu.meal_type,
                dishes=[item.dish.name for item in sorted(menu.items, key=lambda item: item.sort_order)],
                status=row.status,
                created_at=row.created_at,
            )
        )
    return total, items


def week_stats(db: Session, monday) -> list[dict]:
    """某一周每天的预约人数统计（按餐次）"""
    week_end = monday + timedelta(days=4)
    rows = (
        db.query(MealMenu.menu_date, MealMenu.meal_type, func.count(MealReservation.id))
        .join(MealReservation, MealReservation.meal_menu_id == MealMenu.id)
        .filter(
            MealMenu.menu_date >= monday,
            MealMenu.menu_date <= week_end,
            MealReservation.status == ReservationStatus.BOOKED,
        )
        .group_by(MealMenu.menu_date, MealMenu.meal_type)
        .all()
    )
    counts = {(day, meal_type): count for day, meal_type, count in rows}

    result: list[dict] = []
    for offset in range(5):
        day = monday + timedelta(days=offset)
        result.append(
            {
                'date': day.isoformat(),
                'breakfast': counts.get((day, MealType.BREAKFAST), 0),
                'lunch': counts.get((day, MealType.LUNCH), 0),
                'dinner': counts.get((day, MealType.DINNER), 0),
            }
        )
    return result
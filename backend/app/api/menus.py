"""
api/menus.py —— 菜单接口
按周查询、次日菜单、按日设置、Excel 导入导出。
一周统一用 startDate（该周任意一天）表示。
"""

import logging
from datetime import date

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.core.exceptions import bad_request
from app.core.response import ok
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.canteen import DailyMenuIn
from app.schemas.common import dump
from app.services import menu_excel, menu_service
from app.utils.date_utils import monday_of, today_cn

router = APIRouter(prefix='/menus', tags=['菜单'])
logger = logging.getLogger(__name__)

# 导入文件大小上限：2MB
MAX_IMPORT_SIZE = 2 * 1024 * 1024


@router.get('/weekly', summary='按周查询菜单')
def weekly(
    start_date: date | None = Query(default=None, alias='startDate', description='该周任意一天，默认本周'),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    monday = monday_of(start_date or today_cn())
    return ok(dump(menu_service.get_weekly_menu(db, user, monday)))


@router.get('/next-day', summary='次日菜单（首页）')
def next_day(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return ok(dump(menu_service.get_next_day_menu(db, user)))


@router.put('/daily', summary='设置某日某餐菜单')
def set_daily(
    payload: DailyMenuIn,
    user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    menu_service.set_daily_menu(db, user, payload.date, payload.meal_type, payload.dish_ids)
    logger.info(
        '设置菜单 date=%s meal=%s dishes=%s operator=%s',
        payload.date.isoformat(),
        payload.meal_type,
        len(payload.dish_ids),
        user.id,
    )
    return ok()


@router.get('/export', summary='导出菜单 Excel')
def export_menus(
    start_date: date = Query(alias='startDate', description='该周任意一天'),
    _user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    monday = monday_of(start_date)
    stream = menu_excel.export_week(db, monday)
    filename = f'menu_template_{monday.isoformat()}.xlsx'
    return StreamingResponse(
        stream,
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename="{filename}"'},
    )


@router.post('/import', summary='导入菜单 Excel')
async def import_menus(
    file: UploadFile = File(...),
    start_date: date = Query(alias='startDate', description='该周任意一天'),
    user: User = Depends(require_roles(UserRole.CHEF, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    content = await file.read()
    if not content:
        raise bad_request(2001, '文件为空')
    if len(content) > MAX_IMPORT_SIZE:
        raise bad_request(2001, '文件不能超过 2MB')

    result = menu_excel.import_week(db, user, monday_of(start_date), content)
    return ok(result)

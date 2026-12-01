"""
menu_excel.py —— 菜单 Excel 导入导出
导出格式：日期 | 餐次 | 菜品（顿号分隔）
导入按「日期 + 餐次」整餐替换；菜品不存在时自动创建到菜品库。
"""

import io
import logging
from datetime import date, timedelta

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.models.canteen import Dish, MealMenu, MenuItem
from app.models.enums import MealType
from app.models.user import User
from app.services import menu_service
from app.utils.date_utils import is_weekend

logger = logging.getLogger(__name__)

# 餐次中文名 <-> 枚举
MEAL_LABELS = {
    MealType.BREAKFAST: '早餐',
    MealType.LUNCH: '午餐',
    MealType.DINNER: '晚餐',
}
LABEL_TO_MEAL = {label: key for key, label in MEAL_LABELS.items()}

HEADER = ['日期(YYYY-MM-DD)', '餐次(早餐/午餐/晚餐)', '菜品(顿号或逗号分隔)']


def export_week(db: Session, monday: date) -> io.BytesIO:
    """导出某一周（周一到周五）的菜单为 xlsx"""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = '菜单'

    # 表头样式
    for column, title in enumerate(HEADER, start=1):
        cell = sheet.cell(row=1, column=column, value=title)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='2F6FED')
        cell.alignment = Alignment(horizontal='center')

    sheet.column_dimensions['A'].width = 18
    sheet.column_dimensions['B'].width = 20
    sheet.column_dimensions['C'].width = 60

    row_index = 2
    for offset in range(5):
        day = monday + timedelta(days=offset)
        menus = {menu.meal_type: menu for menu in db.query(MealMenu).filter(MealMenu.menu_date == day).all()}
        for meal_type in (MealType.BREAKFAST, MealType.LUNCH, MealType.DINNER):
            menu = menus.get(meal_type)
            dish_names = ''
            if menu and menu.items:
                ordered = sorted(menu.items, key=lambda item: item.sort_order)
                dish_names = '、'.join(item.dish.name for item in ordered)
            sheet.cell(row=row_index, column=1, value=day.isoformat())
            sheet.cell(row=row_index, column=2, value=MEAL_LABELS[meal_type])
            sheet.cell(row=row_index, column=3, value=dish_names)
            row_index += 1

    stream = io.BytesIO()
    workbook.save(stream)
    stream.seek(0)
    logger.info('导出菜单 week_start=%s rows=%s', monday.isoformat(), row_index - 2)
    return stream


def _parse_dishes(text: str | None) -> list[str]:
    """解析菜品单元格：支持顿号、逗号、中文逗号分隔"""
    if not text:
        return []
    normalized = str(text).replace('，', '、').replace(',', '、')
    return [item.strip() for item in normalized.split('、') if item.strip()]


def import_week(db: Session, user: User, monday: date, content: bytes) -> dict[str, int]:
    """导入某一周的菜单，返回新增/更新统计"""
    try:
        workbook = load_workbook(io.BytesIO(content), data_only=True)
    except Exception as exc:  # noqa: BLE001
        raise bad_request(2001, '无法解析 Excel 文件，请使用导出的模板') from exc

    sheet = workbook.active
    week_end = monday + timedelta(days=4)

    created = 0
    updated = 0
    skipped = 0

    # 按「日期 + 餐次」聚合
    grouped: dict[tuple[date, str], list[str]] = {}
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        raw_date, raw_meal, raw_dishes = (list(row) + [None, None, None])[:3]

        try:
            day = date.fromisoformat(str(raw_date).strip()[:10])
        except ValueError:
            skipped += 1
            continue

        meal_type = LABEL_TO_MEAL.get(str(raw_meal or '').strip())
        if not meal_type:
            skipped += 1
            continue

        if day < monday or day > week_end or is_weekend(day):
            skipped += 1
            continue

        grouped[(day, meal_type)] = _parse_dishes(raw_dishes)

    if not grouped:
        raise bad_request(2001, '文件中没有可导入的菜单数据')

    for (day, meal_type), dish_names in grouped.items():
        menu = db.query(MealMenu).filter(MealMenu.menu_date == day, MealMenu.meal_type == meal_type).first()
        if menu:
            updated += 1
        else:
            menu = MealMenu(menu_date=day, meal_type=meal_type, created_by=user.id)
            db.add(menu)
            db.flush()
            created += 1

        # Excel 中该餐次为空时同样禁止清空已有预约的菜单
        if not dish_names:
            menu_service.ensure_menu_can_clear(db, menu)
        menu.items.clear()
        for index, dish_name in enumerate(dict.fromkeys(dish_names)):
            dish = db.query(Dish).filter(Dish.name == dish_name).first()
            if not dish:
                dish = Dish(name=dish_name)
                db.add(dish)
                db.flush()
            menu.items.append(MenuItem(dish_id=dish.id, sort_order=index))

    db.commit()
    logger.info(
        '导入菜单 week_start=%s created=%s updated=%s skipped=%s operator=%s',
        monday.isoformat(),
        created,
        updated,
        skipped,
        user.id,
    )
    return {'created': created, 'updated': updated, 'skipped': skipped}

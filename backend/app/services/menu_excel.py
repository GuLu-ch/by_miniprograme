"""
menu_excel.py —— 菜单 Excel 模板与导入

模板对齐旧版使用习惯：
- 列：日期 | 星期 | 餐次 | 菜品名称 | 菜品类型
- 仅周一至周五；早餐 5 行、午餐 6 行、晚餐 5 行
- 已有菜单会预填，菜多时自动增加行
- 日期 / 星期 / 餐次纵向合并，导入时向下沿用
"""

import io
import logging
import re
from datetime import date, datetime, timedelta

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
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
MEAL_ALIASES = {
    **LABEL_TO_MEAL,
    '早饭': MealType.BREAKFAST,
    '早点': MealType.BREAKFAST,
    '早': MealType.BREAKFAST,
    'breakfast': MealType.BREAKFAST,
    '中餐': MealType.LUNCH,
    '午饭': MealType.LUNCH,
    '中午': MealType.LUNCH,
    'lunch': MealType.LUNCH,
    '晚饭': MealType.DINNER,
    '晚': MealType.DINNER,
    'dinner': MealType.DINNER,
}

WEEKDAYS = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
TEMPLATE_SLOTS = {
    MealType.BREAKFAST: 5,
    MealType.LUNCH: 6,
    MealType.DINNER: 5,
}
DISH_TYPES = ['主食', '荤菜', '素菜', '汤品', '小菜', '凉菜', '其他']

HEADER = ['日期', '星期', '餐次', '菜品名称', '菜品类型']
HEADER_FILL = PatternFill('solid', fgColor='1F6FEB')
HEADER_FONT = Font(color='FFFFFF', bold=True, size=11)
BODY_FONT = Font(color='1F2937', size=10.5)
DAY_FILL = PatternFill('solid', fgColor='F8FAFC')
MEAL_FILLS = {
    MealType.BREAKFAST: PatternFill('solid', fgColor='FFF8EC'),
    MealType.LUNCH: PatternFill('solid', fgColor='F2FBF5'),
    MealType.DINNER: PatternFill('solid', fgColor='F5F3FF'),
}
GRID = Side(style='thin', color='DCE3EC')
CELL_BORDER = Border(left=GRID, right=GRID, top=GRID, bottom=GRID)


def _cell_text(value: object) -> str:
    """单元格转文本，兼容 Excel 日期格式。"""
    if value is None:
        return ''
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value).strip()


def _parse_day(value: object) -> date | None:
    """兼容 2026-12-01 / 2026/12/1 / 2026年12月1日 / Excel 日期。"""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    text = text.split(' ')[0].split('T')[0]
    match = re.search(r'(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})', text)
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _normalize_meal(value: object) -> str | None:
    """餐次别名归一。"""
    text = _cell_text(value).lower()
    return MEAL_ALIASES.get(text) if text else None


def _normalize_type(value: object) -> str | None:
    """菜品类型：留空返回 None，已知类型原样，自定义类型保留。"""
    text = _cell_text(value)
    if not text:
        return None
    if text in DISH_TYPES:
        return text
    for dish_type in DISH_TYPES:
        if dish_type in text:
            return dish_type
    return text[:30]


def _style_sheet(sheet, widths: list[int], header_height: int = 26) -> None:
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center', vertical='center')
    sheet.row_dimensions[1].height = header_height
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.freeze_panes = 'A2'


def export_week(db: Session, monday: date) -> io.BytesIO:
    """导出某一周的菜单模板（周一至周五，旧版格式）。"""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = '菜单'
    sheet.append(HEADER)
    _style_sheet(sheet, [13, 8, 10, 26, 12])

    cursor = 2
    for offset in range(5):
        day = monday + timedelta(days=offset)
        day_first = cursor
        menus = {
            menu.meal_type: menu
            for menu in db.query(MealMenu).filter(MealMenu.menu_date == day).all()
        }

        for meal_type in (MealType.BREAKFAST, MealType.LUNCH, MealType.DINNER):
            menu = menus.get(meal_type)
            items = sorted(menu.items, key=lambda item: item.sort_order) if menu else []
            row_count = max(TEMPLATE_SLOTS[meal_type], len(items))
            meal_first = cursor

            for slot in range(row_count):
                item = items[slot] if slot < len(items) else None
                sheet.cell(row=cursor, column=1, value=day.isoformat())
                sheet.cell(row=cursor, column=2, value=WEEKDAYS[day.weekday()])
                sheet.cell(row=cursor, column=3, value=MEAL_LABELS[meal_type])
                sheet.cell(row=cursor, column=4, value=item.dish.name if item else '')
                sheet.cell(
                    row=cursor,
                    column=5,
                    value=(item.dish.category or '') if item else '',
                )
                for column in range(1, 6):
                    cell = sheet.cell(row=cursor, column=column)
                    cell.border = CELL_BORDER
                    cell.font = BODY_FONT
                    cell.alignment = Alignment(
                        horizontal='left' if column == 4 else 'center',
                        vertical='center',
                    )
                sheet.row_dimensions[cursor].height = 22
                cursor += 1

            sheet.merge_cells(
                start_row=meal_first,
                start_column=3,
                end_row=cursor - 1,
                end_column=3,
            )
            meal_cell = sheet.cell(row=meal_first, column=3)
            meal_cell.alignment = Alignment(horizontal='center', vertical='center')
            meal_cell.fill = MEAL_FILLS[meal_type]

        sheet.merge_cells(
            start_row=day_first,
            start_column=1,
            end_row=cursor - 1,
            end_column=1,
        )
        sheet.merge_cells(
            start_row=day_first,
            start_column=2,
            end_row=cursor - 1,
            end_column=2,
        )
        for column in (1, 2):
            cell = sheet.cell(row=day_first, column=column)
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.fill = DAY_FILL
            cell.font = Font(color='0F172A', size=10.5, bold=column == 1)

    tips = workbook.create_sheet('填写说明')
    for line in (
        ['项目', '说明'],
        ['日期', '必填，格式 2026-12-01；同一日期的行可以合并，导入时向下沿用'],
        ['星期', '仅用于查看，可留空；导入时按日期判断'],
        ['餐次', '必填：早餐 / 午餐 / 晚餐；同一餐次可以合并单元格'],
        ['菜品名称', '必填，一道菜一行；早餐 5 行、午餐 6 行、晚餐 5 行，菜多可插入行'],
        ['菜品类型', f'可选：{"、".join(DISH_TYPES)}；留空按「其他」处理'],
        ['周末', '周六日不供餐，模板中不包含周末'],
        ['导入规则', '同一天同一餐的多行会整体替换原菜单；空行自动跳过'],
    ):
        tips.append(line)
    _style_sheet(tips, [14, 64], header_height=24)
    for row in tips.iter_rows(min_row=2, max_row=tips.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical='center', wrap_text=True)
            cell.font = BODY_FONT

    stream = io.BytesIO()
    workbook.save(stream)
    stream.seek(0)
    logger.info('导出菜单模板 week_start=%s rows=%s', monday.isoformat(), cursor - 2)
    return stream


def import_week(db: Session, user: User, monday: date, content: bytes) -> dict[str, int]:
    """导入旧版模板格式的菜单，返回新增/更新/跳过统计。"""
    try:
        workbook = load_workbook(io.BytesIO(content), data_only=True)
    except Exception as exc:  # noqa: BLE001
        raise bad_request(2001, '无法解析 Excel 文件，请使用导出的菜单模板') from exc

    sheet = workbook['菜单'] if '菜单' in workbook.sheetnames else workbook.worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise bad_request(2001, '表格是空的')

    header = [_cell_text(cell).replace(' ', '') for cell in rows[0]]

    def find_column(*names: str) -> int | None:
        for index, title in enumerate(header):
            if title in names:
                return index
        for index, title in enumerate(header):
            if any(name and name in title for name in names):
                return index
        return None

    col_date = find_column('日期', 'date')
    col_meal = find_column('餐次', 'meal')
    col_name = find_column('菜品名称', '菜名', 'name', 'dish')
    col_type = find_column('菜品类型', '类型', 'type')
    if col_date is None or col_meal is None or col_name is None:
        raise bad_request(2001, '表头不完整，需要「日期 / 餐次 / 菜品名称」三列，请下载最新模板')

    grouped: dict[tuple[date, str], list[tuple[str, str | None]]] = {}
    skipped = 0
    last_day: date | None = None
    last_meal: str | None = None
    week_end = monday + timedelta(days=4)

    for row in rows[1:]:
        cells = list(row) + [None] * 8
        if not any(_cell_text(cells[index]) for index in (col_date, col_meal, col_name)):
            continue  # 整行空白

        if _cell_text(cells[col_date]):
            parsed_day = _parse_day(cells[col_date])
            if parsed_day is None:
                skipped += 1
                last_day = None
                continue
            last_day = parsed_day

        if _cell_text(cells[col_meal]):
            parsed_meal = _normalize_meal(cells[col_meal])
            if parsed_meal is None:
                skipped += 1
                last_meal = None
                continue
            last_meal = parsed_meal

        name = _cell_text(cells[col_name])
        if not name:
            continue  # 模板预留空位

        if last_day is None or last_meal is None:
            skipped += 1
            continue
        if last_day < monday or last_day > week_end or is_weekend(last_day):
            skipped += 1
            continue

        raw_type = _cell_text(cells[col_type]) if col_type is not None else ''
        grouped.setdefault((last_day, last_meal), []).append((name[:100], raw_type))

    if not grouped:
        raise bad_request(2001, '文件中没有可导入的菜单数据')

    created = 0
    updated = 0
    for (day, meal_type), dish_rows in sorted(grouped.items()):
        menu = (
            db.query(MealMenu)
            .filter(MealMenu.menu_date == day, MealMenu.meal_type == meal_type)
            .first()
        )
        if menu:
            updated += 1
        else:
            menu = MealMenu(menu_date=day, meal_type=meal_type, created_by=user.id)
            db.add(menu)
            db.flush()
            created += 1

        # 同一天同一餐整体替换；空菜品不允许清空已有预约的餐次
        if not dish_rows:
            menu_service.ensure_menu_can_clear(db, menu)
        menu.items.clear()

        seen: set[str] = set()
        sort_order = 0
        for name, raw_type in dish_rows:
            dish_name = name.strip()
            if not dish_name or dish_name in seen:
                continue
            seen.add(dish_name)

            category = _normalize_type(raw_type)
            dish = db.query(Dish).filter(Dish.name == dish_name).first()
            if not dish:
                dish = Dish(name=dish_name, category=category or '其他')
                db.add(dish)
                db.flush()
            elif category and (dish.category or '其他') != category:
                dish.category = category

            menu.items.append(MenuItem(dish_id=dish.id, sort_order=sort_order))
            sort_order += 1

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

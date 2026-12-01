"""
settings_service.py —— 系统设置读写
只允许修改白名单内的键，且每个键有独立的格式校验，防止非法值破坏核心功能。
"""

import logging
import re

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.models.system import SystemSetting

logger = logging.getLogger(__name__)

# 键白名单：key -> (默认值, 说明, 校验规则)
_SETTING_SCHEMA: dict[str, tuple[str, str, str]] = {
    'reservation_deadline_time': ('20:00', '次日就餐预约截止时间', 'time'),
    'meal_time_breakfast': ('07:00-09:00', '早餐供应时间', 'range'),
    'meal_time_lunch': ('11:30-13:30', '午餐供应时间', 'range'),
    'meal_time_dinner': ('17:30-19:30', '晚餐供应时间', 'range'),
    'remind_enabled': ('false', '预约提醒开关', 'bool'),
    'remind_time': ('19:00', '预约提醒时间', 'time'),
    'remind_template_id': ('', '订阅消息模板 ID', 'text'),
}

# HH:MM 格式
_TIME_PATTERN = re.compile(r'^([01]?\d|2[0-3]):[0-5]\d$')


def _validate_value(key: str, value: str) -> None:
    """按键的规则校验值，非法直接拒绝"""
    schema = _SETTING_SCHEMA.get(key)
    if not schema:
        return
    rule = schema[2]

    def check_time(text: str, label: str) -> None:
        if not _TIME_PATTERN.match(text):
            raise bad_request(2001, f'{label}格式应为 HH:MM（如 20:00）')

    if rule == 'time':
        check_time(value, '时间')
        return

    if rule == 'range':
        parts = value.split('-')
        if len(parts) != 2:
            raise bad_request(2001, '供应时间格式应为 HH:MM-HH:MM（如 11:30-13:30）')
        check_time(parts[0].strip(), '开始时间')
        check_time(parts[1].strip(), '结束时间')
        return

    if rule == 'bool':
        if value not in ('true', 'false'):
            raise bad_request(2001, '开关值应为 true / false')
        return


def get_value(db: Session, key: str, default: str = '') -> str:
    """读取单个设置值"""
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    return row.value if row else default


def get_deadline_time(db: Session) -> str:
    """预约截止时间（HH:MM），默认 20:00；库中值非法时回退默认"""
    value = get_value(db, 'reservation_deadline_time', '20:00')
    return value if _TIME_PATTERN.match(value) else '20:00'


def get_meal_time_text(db: Session, meal_type: str) -> str:
    """某餐次的供应时间文本，如 11:30-13:30"""
    return get_value(db, f'meal_time_{meal_type}', '11:30-13:30')


def get_meal_end(db: Session, meal_type: str) -> tuple[int, int]:
    """某餐次的结束时间（时, 分），用于判断是否已就餐结束；非法值回退 20:00"""
    text = get_meal_time_text(db, meal_type)
    end = text.split('-')[-1] if '-' in text else text
    if not _TIME_PATTERN.match(end.strip()):
        return 20, 0
    hour, minute = end.strip().split(':')
    return int(hour), int(minute)


def get_meal_times(db: Session) -> dict[str, str]:
    """全部餐次的供应时间"""
    return {meal_type: get_meal_time_text(db, meal_type) for meal_type in ('breakfast', 'lunch', 'dinner')}


def list_settings(db: Session) -> list[SystemSetting]:
    """全部设置项"""
    return db.query(SystemSetting).order_by(SystemSetting.id).all()


def update_settings(db: Session, items: list[tuple[str, str]]) -> None:
    """批量更新设置（白名单校验，不存在则新增）"""
    for key, value in items:
        if key not in _SETTING_SCHEMA:
            raise bad_request(2001, f'不支持的设置项：{key}')
        _validate_value(key, value)

    for key, value in items:
        row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if row:
            row.value = value
        else:
            db.add(SystemSetting(key=key, value=value, description=_SETTING_SCHEMA[key][1]))
    db.commit()
    logger.info('更新系统设置 keys=%s', ','.join(key for key, _ in items))

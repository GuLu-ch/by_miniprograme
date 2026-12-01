"""
date_utils.py —— 时间工具
服务器时区不可控，统一按东八区（Asia/Shanghai）计算。
"""

from datetime import date, datetime, timedelta, timezone

CN_TZ = timezone(timedelta(hours=8))

# 周一到周五的中文简称
WEEKDAY_NAMES = ['一', '二', '三', '四', '五', '六', '日']


def now_cn() -> datetime:
    """当前东八区时间（naive，便于与数据库中的 naive 时间比较）"""
    return datetime.now(CN_TZ).replace(tzinfo=None)


def today_cn() -> date:
    """当前东八区日期"""
    return now_cn().date()


def monday_of(d: date) -> date:
    """某日期所在周的周一"""
    return d - timedelta(days=d.weekday())


def week_key_of(d: date) -> str:
    """日期对应的 ISO 周标识，如 2026-W49"""
    iso = d.isocalendar()
    return f'{iso.year}-W{iso.week:02d}'


def monday_from_week_key(week_key: str) -> date:
    """由周标识反推周一日期"""
    year_part, week_part = week_key.split('-W')
    return date.fromisocalendar(int(year_part), int(week_part), 1)


def is_weekend(d: date) -> bool:
    """是否周末"""
    return d.weekday() >= 5


def next_meal_date(today: date) -> date:
    """下一个供餐日：周一到周四为次日，周五到周日为下周一"""
    weekday = today.weekday()
    if weekday <= 3:  # 周一到周四
        return today + timedelta(days=1)
    if weekday == 4:  # 周五
        return today + timedelta(days=3)
    if weekday == 5:  # 周六
        return today + timedelta(days=2)
    return today + timedelta(days=1)  # 周日


def deadline_of(meal_date: date, time_text: str) -> datetime:
    """某天餐次的预约截止时间：前一天 + 配置的时刻（如 20:00）"""
    hour, minute = (int(part) for part in time_text.split(':'))
    day_before = meal_date - timedelta(days=1)
    return datetime(day_before.year, day_before.month, day_before.day, hour, minute)

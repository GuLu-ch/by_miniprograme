"""
privacy.py —— 敏感信息脱敏
日志中禁止出现完整手机号，统一使用 mask_phone 处理。
"""


def mask_phone(phone: str | None) -> str:
    """手机号脱敏：13800000003 -> 138****0003"""
    if not phone:
        return '-'
    value = str(phone)
    if len(value) < 7:
        return value
    return f'{value[:3]}****{value[-4:]}'

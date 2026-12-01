"""
common.py —— 通用 Schema 基类
统一使用 camelCase 输出，与小程序端字段保持一致；
时间统一序列化为 `YYYY-MM-DD HH:mm:ss`（空格分隔，不用 T）。
"""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """所有输出模型的基类：自动转 camelCase，支持从 ORM 对象读取"""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        # 所有字符串先去除首尾空白，再进行非空和长度校验，避免纯空格绕过必填
        str_strip_whitespace=True,
    )


def _normalize(value: Any) -> Any:
    """把日期时间统一格式化为空格分隔的字符串"""
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(value, date):
        return value.strftime('%Y-%m-%d')
    if isinstance(value, list):
        return [_normalize(item) for item in value]
    if isinstance(value, dict):
        return {key: _normalize(item) for key, item in value.items()}
    return value


def dump(model: BaseModel) -> dict[str, Any]:
    """序列化为 camelCase 字典，时间统一为 `YYYY-MM-DD HH:mm:ss`"""
    return _normalize(model.model_dump(by_alias=True))


def format_datetime(value: datetime) -> str:
    """按全局规范格式化时间"""
    return value.strftime('%Y-%m-%d %H:%M:%S')

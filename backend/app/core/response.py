"""
response.py —— 统一响应结构
格式：{ "code": 0, "message": "ok", "data": ... }
分页列表统一返回 { "total": N, "list": [...] }
"""

from typing import Any, TypeVar

from fastapi.responses import JSONResponse
from sqlalchemy.orm import Query

T = TypeVar('T')


def ok(data: Any = None, message: str = 'ok') -> dict[str, Any]:
    """成功响应"""
    return {'code': 0, 'message': message, 'data': data}


def fail(code: int, message: str, http_status: int = 400) -> JSONResponse:
    """失败响应（JSONResponse，便于指定 HTTP 状态码）"""
    return JSONResponse(
        status_code=http_status,
        content={'code': code, 'message': message, 'data': None},
    )


def paginate(query: Query, page: int, page_size: int) -> tuple[int, list[Any]]:
    """统一分页：返回 (总数, 当前页数据)"""
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return total, rows


"""
exceptions.py —— 业务异常
所有业务错误统一抛出 ApiException，由全局异常处理器转成标准响应。
错误码与 doc/API接口文档.md 第 0.2 节保持一致。
"""


class ApiException(Exception):
    """业务异常：code 为业务错误码，http_status 为 HTTP 状态码"""

    def __init__(self, code: int, message: str, http_status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


# ===== 常用异常快捷构造 =====

def unauthorized(message: str = '登录已失效，请重新登录') -> ApiException:
    """未登录 / token 失效"""
    return ApiException(1001, message, 401)


def forbidden(message: str = '无权限访问') -> ApiException:
    """权限不足"""
    return ApiException(1002, message, 403)


def not_found(message: str = '资源不存在') -> ApiException:
    """资源不存在"""
    return ApiException(1003, message, 404)


def bad_request(code: int, message: str) -> ApiException:
    """参数或业务校验失败"""
    return ApiException(code, message, 400)

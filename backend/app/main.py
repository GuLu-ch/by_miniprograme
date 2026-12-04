"""
main.py —— FastAPI 入口
挂载路由、统一异常处理、请求日志、静态文件目录，启动时建表并写入演示数据。
"""

import logging
import re
import time
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import (
    auth,
    certificates,
    departments,
    dishes,
    exercise,
    feedback,
    menus,
    quarterly,
    ratings,
    reservations,
    sport_types,
    upload,
    users,
    votes,
    wishes,
)
from app.api import settings as settings_api
from app.core.config import settings
from app.core.database import init_db
from app.core.exceptions import ApiException
from app.core.logging import setup_logging
from app.core.response import fail, ok
from app.core.security import decode_token
from app.seed import seed_data
from app.utils.privacy import mask_phone

logger = logging.getLogger(__name__)

# 查询串中不允许写入日志的字段
SENSITIVE_QUERY_KEYS = {'code', 'token', 'password'}
PHONE_PATTERN = re.compile(r'^1[3-9]\d{9}$')
# 外部探活工具会频繁请求这些路径，不写入业务日志，避免刷屏
NOISE_PATHS = {'/v1/models', '/favicon.ico'}


def _safe_query(request: Request) -> str:
    """脱敏后的 query 字符串，避免日志泄露 token、完整手机号"""
    items: list[str] = []
    for key, value in request.query_params.multi_items():
        if key.lower() in SENSITIVE_QUERY_KEYS:
            items.append(f'{key}=***')
        elif PHONE_PATTERN.match(value):
            items.append(f'{key}={mask_phone(value)}')
        else:
            items.append(f'{key}={value}')
    return '&'.join(items) or '-'


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """启动：初始化日志、建表、写入演示数据"""
    setup_logging()
    settings.validate_production()
    logger.info('应用启动：%s | 环境：%s', settings.app_name, settings.app_env)
    logger.info('数据库：%s | 上传目录：%s | 微信模拟：%s', settings.db_file, settings.upload_path, settings.use_mock_wx)
    init_db()
    # 演示数据仅用于本地开发和自动化测试，正式环境不得写入
    if settings.seed_demo_data:
        seed_data()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    logger.info('数据库与演示数据初始化完成')
    yield
    logger.info('应用关闭')


app = FastAPI(
    title=settings.app_name,
    version='0.1.0',
    description='博涯小程序（食堂 / 打卡 / 个人中心）后端接口',
    lifespan=lifespan,
)

# 开发阶段允许跨域，便于后台管理端联调
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)


# ===== 请求日志 =====

@app.middleware('http')
async def log_requests(request: Request, call_next):
    """记录每个请求的方法、路径、状态码、耗时与用户"""
    started = time.perf_counter()

    # 从 token 中解析用户 id（不查库，失败不影响请求）
    user_id = '-'
    authorization = request.headers.get('authorization', '')
    if authorization.startswith('Bearer '):
        parsed = decode_token(authorization[7:].strip())
        if parsed is not None:
            user_id = str(parsed)

    try:
        response = await call_next(request)
    except Exception:
        elapsed = (time.perf_counter() - started) * 1000
        logger.exception(
            '请求异常 %s %s (%.0fms) user=%s',
            request.method,
            request.url.path,
            elapsed,
            user_id,
        )
        raise

    elapsed = (time.perf_counter() - started) * 1000
    response.headers['X-Process-Time'] = f'{elapsed:.0f}ms'
    if request.url.path in NOISE_PATHS:
        return response

    status = response.status_code
    level = logging.INFO if status < 400 else logging.WARNING
    logger.log(
        level,
        '%s %s -> %s (%.0fms) user=%s query=%s',
        request.method,
        request.url.path,
        status,
        elapsed,
        user_id,
        _safe_query(request),
    )
    return response


# ===== 全局异常处理 =====

@app.exception_handler(ApiException)
async def handle_api_exception(request: Request, exc: ApiException) -> JSONResponse:
    """业务异常：记录为警告，便于排查业务规则触发情况"""
    logger.warning(
        '业务异常 %s %s code=%s message=%s',
        request.method,
        request.url.path,
        exc.code,
        exc.message,
    )
    return fail(exc.code, exc.message, exc.http_status)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """参数校验异常"""
    first = exc.errors()[0]
    location = '.'.join(str(part) for part in first.get('loc', []) if part != 'body')
    detail = f'{location} {first.get("msg", "")}'.strip()
    logger.warning('参数校验失败 %s %s: %s', request.method, request.url.path, detail)
    return fail(2001, f'参数校验失败：{detail}', 400)


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """未匹配路由、方法不允许等框架错误也使用统一响应结构。"""
    code_map = {401: 1001, 403: 1002, 404: 1003}
    code = code_map.get(exc.status_code, 2001 if exc.status_code < 500 else 5000)
    message = '资源不存在' if exc.status_code == 404 else str(exc.detail)
    if request.url.path not in NOISE_PATHS:
        logger.warning('HTTP 异常 %s %s status=%s', request.method, request.url.path, exc.status_code)
    return fail(code, message, exc.status_code)


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    """未捕获异常：记录完整堆栈"""
    logger.exception('未处理异常 %s %s', request.method, request.url.path)
    return fail(5000, '服务器内部错误', 500)


# ===== 路由 =====

api_router = APIRouter(prefix='/api')
for module_router in (
    auth.router,
    users.router,
    departments.router,
    dishes.router,
    menus.router,
    reservations.router,
    feedback.router,
    ratings.router,
    votes.router,
    wishes.router,
    exercise.router,
    quarterly.router,
    certificates.router,
    sport_types.router,
    settings_api.router,
    upload.router,
):
    api_router.include_router(module_router)


@api_router.get('/health', tags=['系统'], summary='健康检查')
def health() -> dict:
    return ok({'status': 'up'})


@app.get('/health', include_in_schema=False)
def health_root() -> dict:
    """根路径健康检查（供探活工具使用，避免 404 噪音）"""
    return ok({'status': 'up'})


app.include_router(api_router)

# 上传文件静态目录（须在挂载前创建）
settings.upload_path.mkdir(parents=True, exist_ok=True)
app.mount('/uploads', StaticFiles(directory=settings.upload_path), name='uploads')

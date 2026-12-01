"""
logging.py —— 日志配置
同时输出到控制台与文件（logs/app.log，按 5MB 轮转，保留 5 份）。
所有业务模块通过 logging.getLogger(__name__) 记录日志，便于排查问题。
"""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import BASE_DIR

# 日志目录可通过环境变量覆盖（测试时指向临时目录，避免污染开发日志）
LOG_DIR = Path(os.getenv('LOG_DIR', str(BASE_DIR / 'logs')))

# 日志格式：时间 | 级别 | 模块 | 内容
LOG_FORMAT = '%(asctime)s | %(levelname)-7s | %(name)s | %(message)s'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'


def setup_logging(level: int = logging.INFO) -> None:
    """初始化日志：控制台 + 轮转文件"""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    root = logging.getLogger()
    root.setLevel(level)

    # 避免热重载时重复添加 handler
    for handler in list(root.handlers):
        root.removeHandler(handler)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = RotatingFileHandler(
        LOG_DIR / 'app.log',
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding='utf-8',
    )
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    # 降低第三方库噪音
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)
    logging.getLogger('uvicorn.access').setLevel(logging.WARNING)

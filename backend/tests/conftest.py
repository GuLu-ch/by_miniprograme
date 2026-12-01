"""
conftest.py —— 测试前置与数据库隔离
在导入应用前把数据库指向临时文件，避免污染开发数据。
每个测试前重建数据库并写入演示数据，消除测试顺序依赖。
"""

import os
import tempfile
from pathlib import Path

import pytest

# 必须在导入 app 之前设置
_TEMP_DIR = Path(tempfile.mkdtemp(prefix='by-test-'))
os.environ['DB_PATH'] = str(_TEMP_DIR / 'test.db')
os.environ['UPLOAD_DIR'] = str(_TEMP_DIR / 'uploads')
os.environ['LOG_DIR'] = str(_TEMP_DIR / 'logs')
os.environ['WX_MOCK'] = 'true'


@pytest.fixture(autouse=True)
def reset_database():
    """每个测试使用独立、完整的数据库状态。"""
    from app.core.database import Base, engine, init_db
    from app.seed import seed_data

    Base.metadata.drop_all(bind=engine)
    init_db()
    seed_data()
    yield

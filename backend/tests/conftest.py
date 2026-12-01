"""
conftest.py —— 测试前置
在导入应用前把数据库指向临时文件，避免污染开发数据。
"""

import os
import tempfile
from pathlib import Path

# 必须在导入 app 之前设置
_TEMP_DIR = Path(tempfile.mkdtemp(prefix='by-test-'))
os.environ['DB_PATH'] = str(_TEMP_DIR / 'test.db')
os.environ['UPLOAD_DIR'] = str(_TEMP_DIR / 'uploads')
os.environ['LOG_DIR'] = str(_TEMP_DIR / 'logs')
os.environ['WX_MOCK'] = 'true'

"""
images.py —— 多图字段的序列化与上传归属校验
数据库中用逗号分隔的文本存储多张图片 URL（URL 中不含逗号）。
"""

import re
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.core.exceptions import bad_request
from app.models.system import UploadedFile
from app.models.user import User

# 上传接口生成的文件名：32 位 UUID 十六进制 + 图片扩展名
_UPLOADED_NAME = re.compile(r'^[0-9a-f]{32}\.(jpg|jpeg|png|webp)$')


def dump_images(urls: list[str]) -> str:
    """列表转存储字符串，去空去重"""
    seen: list[str] = []
    for url in urls:
        value = (url or '').strip()
        if value and value not in seen:
            seen.append(value)
    return ','.join(seen)


def load_images(text: str | None, legacy: str | None = None) -> list[str]:
    """存储字符串转列表；旧数据回退到单图字段"""
    if text:
        return [item for item in text.split(',') if item]
    if legacy:
        return [legacy]
    return []


def validate_owned_images(db: Session, user: User, urls: list[str]) -> None:
    """校验图片均来自当前用户通过上传接口产生的文件。"""
    if not urls:
        raise bad_request(2001, '请至少上传一张图片')
    filenames: list[str] = []
    for url in urls:
        path = urlparse(url).path
        filename = Path(path).name
        if '/uploads/' not in path or not _UPLOADED_NAME.match(filename):
            raise bad_request(2001, '图片地址无效，请通过上传接口上传图片')
        filenames.append(filename)

    owned = {
        row.filename
        for row in db.query(UploadedFile.filename)
        .filter(UploadedFile.user_id == user.id, UploadedFile.filename.in_(filenames))
        .all()
    }
    missing = [name for name in filenames if name not in owned]
    if missing:
        raise bad_request(2001, '存在无效或不属于当前用户的图片')

"""
upload.py —— 文件上传服务端校验
按文件头魔数识别真实类型（不信任客户端 content-type，微信临时文件常无扩展名），
大小限制 5MB，文件名 UUID。
"""

from uuid import uuid4

from fastapi import APIRouter, Depends, File, Request, UploadFile

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.exceptions import bad_request
from app.core.response import ok
from app.core.database import SessionLocal
from app.models.system import UploadedFile
from app.models.user import User

router = APIRouter(prefix='/uploads', tags=['文件上传'])

# 文件头魔数 -> (扩展名, 声明用的 content-type)
# 注意：WebP 的 RIFF 头之后第 8–12 字节为 WEBP，需二次确认
_SIGNATURES: list[tuple[bytes, str, str]] = [
    (b'\xff\xd8\xff', '.jpg', 'image/jpeg'),
    (b'\x89PNG\r\n\x1a\n', '.png', 'image/png'),
    (b'RIFF', '.webp', 'image/webp'),
]
# 单文件大小上限：5MB
MAX_SIZE = 5 * 1024 * 1024


def detect_image_type(content: bytes) -> tuple[str, str] | None:
    """按文件头识别图片类型，返回 (扩展名, content-type)，非图片返回 None"""
    for magic, ext, mime in _SIGNATURES:
        if content.startswith(magic):
            # WebP 需要 RIFF....WEBP 完整匹配，排除其他 RIFF 容器（如 WAV/AVI）
            if ext == '.webp' and content[8:12] != b'WEBP':
                return None
            return ext, mime
    return None


@router.post('', summary='上传图片')
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    _user: User = Depends(get_current_user),
) -> dict:
    # 最多多读 1 字节即可判断是否超限，避免把超大文件全部读入内存
    content = await file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise bad_request(2001, '图片不能超过 5MB')
    if not content:
        raise bad_request(2001, '文件为空')

    # 按文件头识别真实类型：微信临时文件常无扩展名 / content-type 为 octet-stream
    detected = detect_image_type(content)
    if not detected:
        raise bad_request(2001, '仅支持 jpg / png / webp 图片')
    ext = detected[0]

    settings.upload_path.mkdir(parents=True, exist_ok=True)
    filename = f'{uuid4().hex}{ext}'
    (settings.upload_path / filename).write_bytes(content)

    # 记录上传归属，后续业务提交时校验图片确属当前用户
    with SessionLocal() as db:
        db.add(UploadedFile(user_id=_user.id, filename=filename))
        db.commit()

    url = f"{str(request.base_url).rstrip('/')}/uploads/{filename}"
    return ok({'url': url})

"""
security.py —— 密码哈希与 JWT
密码使用标准库 pbkdf2_hmac（不引入额外依赖），JWT 使用 PyJWT。
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings

# ===== 密码哈希 =====

_ITERATIONS = 120_000
_ALGORITHM = 'sha256'


def hash_password(password: str) -> str:
    """生成密码哈希，格式：salt$hex"""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(_ALGORITHM, password.encode('utf-8'), salt.encode('utf-8'), _ITERATIONS)
    return f'{salt}${digest.hex()}'


def verify_password(password: str, stored: str | None) -> bool:
    """校验密码"""
    if not stored or '$' not in stored:
        return False
    salt, expected = stored.split('$', 1)
    digest = hashlib.pbkdf2_hmac(_ALGORITHM, password.encode('utf-8'), salt.encode('utf-8'), _ITERATIONS)
    return hmac.compare_digest(digest.hex(), expected)


# ===== JWT =====

def create_token(user_id: int, token_version: int = 0) -> str:
    """签发 token，并记录当前用户的 token 版本号"""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.token_expire_days)
    payload = {'sub': str(user_id), 'ver': token_version, 'exp': expire}
    return jwt.encode(payload, settings.secret_key, algorithm='HS256')


def decode_token_details(token: str) -> tuple[int, int] | None:
    """解析 token，返回 (用户 id, token 版本号)；无效时返回 None"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=['HS256'])
        subject = payload.get('sub')
        if subject is None:
            return None
        version = payload.get('ver', 0)
        return int(subject), int(version)
    except (jwt.PyJWTError, ValueError, TypeError):
        return None


def decode_token(token: str) -> int | None:
    """解析 token，仅返回用户 id（供日志等无需校验版本的场景使用）"""
    details = decode_token_details(token)
    return details[0] if details else None

"""
test_config.py —— 正式环境配置校验
覆盖：默认密钥、微信模拟、演示数据、通配 CORS 必须拒绝启动。
"""

import pytest

from app.core.config import Settings

SAFE_VALUES = {
    'app_env': 'production',
    'secret_key': 'k' * 32,
    'wx_appid': 'wx-appid',
    'wx_secret': 'wx-secret',
    'wx_mock': False,
    'seed_demo_data': False,
    'cors_origins': 'https://admin.example.com',
}


def _production(**overrides: object) -> Settings:
    """构造一份正式环境配置，可按用例覆盖单项"""
    values = dict(SAFE_VALUES)
    values.update(overrides)
    return Settings(**values)


def test_development_skips_validation() -> None:
    """开发环境允许默认值，不阻止启动"""
    Settings(app_env='development').validate_production()


def test_production_accepts_safe_config() -> None:
    """正式环境配置齐全时通过校验"""
    _production().validate_production()


@pytest.mark.parametrize(
    ('overrides', 'keyword'),
    [
        ({'secret_key': 'dev-secret-change-me'}, 'SECRET_KEY'),
        ({'secret_key': 'too-short'}, 'SECRET_KEY'),
        ({'wx_mock': True}, 'WX_MOCK'),
        ({'wx_appid': '', 'wx_secret': ''}, 'WX_APPID'),
        ({'seed_demo_data': True}, 'SEED_DEMO_DATA'),
        ({'cors_origins': '*'}, 'CORS_ORIGINS'),
        ({'cors_origins': 'https://admin.example.com,*'}, 'CORS_ORIGINS'),
    ],
)
def test_production_rejects_unsafe_config(overrides: dict[str, object], keyword: str) -> None:
    """任一安全项不合规都必须拒绝启动"""
    with pytest.raises(RuntimeError) as error:
        _production(**overrides).validate_production()
    assert keyword in str(error.value)

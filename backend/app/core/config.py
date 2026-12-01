"""
config.py —— 应用配置
从环境变量 / .env 读取，未配置时使用开发默认值。
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 目录绝对路径
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """应用配置项"""

    app_name: str = '博涯小程序接口服务'
    # JWT 签名密钥，生产环境必须修改
    secret_key: str = 'dev-secret-change-me'
    # token 有效期（天）
    token_expire_days: int = 7
    # SQLite 数据库文件（相对 backend/）
    db_path: str = 'data/app.db'
    # 上传目录（相对 backend/）
    upload_dir: str = 'uploads'
    # 微信小程序配置
    wx_appid: str = ''
    wx_secret: str = ''
    # 微信登录模拟：开发环境不请求微信服务器
    wx_mock: bool = True

    model_config = SettingsConfigDict(env_file=str(BASE_DIR / '.env'), extra='ignore')

    @property
    def db_file(self) -> Path:
        """数据库文件绝对路径"""
        return BASE_DIR / self.db_path

    @property
    def upload_path(self) -> Path:
        """上传目录绝对路径"""
        return BASE_DIR / self.upload_dir

    @property
    def use_mock_wx(self) -> bool:
        """是否使用微信登录模拟（未配置 AppId 时强制模拟）"""
        return self.wx_mock or not self.wx_appid or not self.wx_secret


settings = Settings()

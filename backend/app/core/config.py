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
    # 运行环境：development / test / production
    app_env: str = 'development'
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
    # 是否写入演示数据；正式环境必须关闭
    seed_demo_data: bool = True
    # 允许跨域来源，多个用英文逗号分隔；开发环境默认全部允许
    cors_origins: str = '*'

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
    def is_production(self) -> bool:
        """是否正式环境"""
        return self.app_env.lower() == 'production'

    @property
    def use_mock_wx(self) -> bool:
        """是否使用微信登录模拟；正式环境禁止静默回退"""
        if self.is_production:
            return False
        return self.wx_mock or not self.wx_appid or not self.wx_secret

    @property
    def allowed_origins(self) -> list[str]:
        """CORS 白名单"""
        return [item.strip() for item in self.cors_origins.split(',') if item.strip()]

    def validate_production(self) -> None:
        """正式环境启动前校验关键安全配置，缺少时直接拒绝启动。"""
        if not self.is_production:
            return
        problems: list[str] = []
        if self.secret_key == 'dev-secret-change-me' or len(self.secret_key) < 32:
            problems.append('SECRET_KEY 必须设置为至少 32 位的随机值')
        if self.use_mock_wx or not self.wx_appid or not self.wx_secret:
            problems.append('必须配置 WX_APPID、WX_SECRET，并关闭 WX_MOCK')
        if self.seed_demo_data:
            problems.append('正式环境必须设置 SEED_DEMO_DATA=false，禁止写入演示账号')
        if not self.cors_origins or self.cors_origins.strip() == '*':
            problems.append('正式环境必须通过 CORS_ORIGINS 配置明确的前端域名')
        if problems:
            raise RuntimeError('正式环境配置不安全：' + '；'.join(problems))


settings = Settings()

"""
wechat.py —— 微信登录
开发环境使用模拟模式：小程序开发版会发送固定的 `mockwx:` 标识，用来模拟同一台微信；
测试或普通联调 code 仍按手机号生成固定 openid，方便多账号联调。
生产环境调用微信接口换取真实 openid。
对微信侧错误码做了完整映射，网络异常/限流/配置错误分别给出可读提示。
"""

import httpx

from app.core.config import settings
from app.core.exceptions import ApiException

_WX_URL = 'https://api.weixin.qq.com/sns/jscode2session'

# 开发模拟：小程序开发版发送的固定前缀，同一台设备始终映射为同一个模拟微信
MOCK_WX_CODE_PREFIX = 'mockwx:'

# 微信 jscode2session 错误码 -> 提示
# 文档：https://developers.weixin.qq.com/miniprogram/dev/OpenApiDoc/user-login/code2Session.html
_WX_ERROR_MESSAGES: dict[int, str] = {
    -1: '微信系统繁忙，请稍后重试',
    40029: '登录凭证已失效，请退出小程序重新进入',
    45011: '微信接口限流，请稍后重试',
    40226: '登录凭证已被使用，请重试',
    40013: '小程序配置有误，请联系管理员',
}


def code_to_openid(code: str, phone: str) -> str:
    """用 wx.login 的 code 换取 openid（code 只能使用一次，且有效期 5 分钟）"""
    if settings.use_mock_wx:
        # 开发版小程序传入固定 mockwx: 标识，模拟「同一微信」；否则按手机号模拟不同微信
        if code.startswith(MOCK_WX_CODE_PREFIX):
            return f'mock-{code.removeprefix(MOCK_WX_CODE_PREFIX)}'
        return f'mock-{phone}'

    try:
        response = httpx.get(
            _WX_URL,
            params={
                'appid': settings.wx_appid,
                'secret': settings.wx_secret,
                'js_code': code,
                'grant_type': 'authorization_code',
            },
            timeout=5,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.TimeoutException as exc:
        raise ApiException(2001, '微信登录超时，请稍后重试') from exc
    except Exception as exc:  # noqa: BLE001 - 网络异常统一转为业务异常
        raise ApiException(2001, '微信登录失败，请稍后重试') from exc

    openid = data.get('openid')
    if not openid:
        errcode = data.get('errcode')
        message = _WX_ERROR_MESSAGES.get(errcode, f"微信登录失败（{errcode}）")
        raise ApiException(2001, message)
    return str(openid)

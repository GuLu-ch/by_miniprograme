/**
 * wx.ts —— 微信原生 API 的 Promise 封装
 * 原生 API 以回调形式提供，这里统一转成 Promise，页面中使用 async/await。
 */

/** 开发版模拟微信标识的本地存储键 */
const MOCK_CODE_KEY = 'by_mock_wx_code';

/** 后端约定的开发模拟前缀 */
const MOCK_CODE_PREFIX = 'mockwx:';

/**
 * 开发版模拟同一个微信：
 * 同一开发者工具的 Storage 始终返回同一个 code，后端据此映射到同一个 openid，
 * 从而可以真实验证「一个微信只能绑定一个账号」。
 */
const getMockWxCode = (): string => {
  const stored = wx.getStorageSync(MOCK_CODE_KEY) as string;
  if (stored) {
    return `${MOCK_CODE_PREFIX}${stored}`;
  }

  const value = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
  wx.setStorageSync(MOCK_CODE_KEY, value);
  return `${MOCK_CODE_PREFIX}${value}`;
};

/** 获取微信登录 code（供后端换取 openid） */
export const getLoginCode = (): Promise<string> => {
  // 开发版直接使用固定模拟标识，避免每次 wx.login 生成随机 code 被当成不同微信
  if (wx.getAccountInfoSync().miniProgram.envVersion === 'develop') {
    return Promise.resolve(getMockWxCode());
  }

  return new Promise((resolve, reject) => {
    wx.login({
      success: (res) => {
        if (res.code) {
          resolve(res.code);
        } else {
          reject(new Error('获取微信登录凭证失败'));
        }
      },
      fail: (err) => reject(new Error(err.errMsg)),
    });
  });
};

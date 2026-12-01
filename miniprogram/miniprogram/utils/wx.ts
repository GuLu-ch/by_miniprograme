/**
 * wx.ts —— 微信原生 API 的 Promise 封装
 * 原生 API 以回调形式提供，这里统一转成 Promise，页面中使用 async/await。
 */

/** 获取微信登录 code（供后端换取 openid） */
export const getLoginCode = (): Promise<string> => {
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

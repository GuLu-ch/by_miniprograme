/**
 * app.ts —— 小程序入口
 * onLaunch 时检查本地登录态：
 * - 无 token：跳转登录页
 * - 有 token：调用 /auth/me 校验并刷新用户信息；失效时由 request.ts 清除登录态并跳转
 */

import { isLoggedIn, setUser } from './utils/auth';
import { getMe } from './api/auth';
import { BIND_INFO_PAGE, LOGIN_PAGE } from './config/index';

App<IAppOption>({
  globalData: {
    userInfo: undefined,
  },

  onLaunch() {
    this.checkLogin();
  },

  /** 检查登录态 */
  checkLogin() {
    // 本地无 token，直接跳登录页
    if (!isLoggedIn()) {
      this.redirectToLogin();
      return;
    }

    // 有 token，向后端校验有效性并刷新用户信息
    getMe()
      .then((user) => {
        setUser(user);
        // 首次登录未完成性别绑定：无论是否中途退出，都必须继续完善资料
        if (!user.gender) {
          const pages = getCurrentPages();
          const current = pages.length > 0 ? `/${pages[pages.length - 1].route}` : '';
          if (current !== BIND_INFO_PAGE) {
            wx.reLaunch({ url: BIND_INFO_PAGE });
          }
        }
      })
      .catch(() => {
        // 失败由 request.ts 统一处理（清除登录态并跳转登录页）
      });
  },

  /** 跳转登录页（当前已在登录页时不重复跳转，避免闪烁） */
  redirectToLogin() {
    const pages = getCurrentPages();
    const current = pages.length > 0 ? `/${pages[pages.length - 1].route}` : '';
    if (current === LOGIN_PAGE) return;
    wx.reLaunch({ url: LOGIN_PAGE });
  },
});

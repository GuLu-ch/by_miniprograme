/// <reference path="./types/index.d.ts" />

/** 小程序全局数据 */
interface IAppOption {
  globalData: {
    userInfo?: WechatMiniprogram.UserInfo;
  };
  /** 检查登录态 */
  checkLogin: () => void;
  /** 跳转登录页 */
  redirectToLogin: () => void;
}

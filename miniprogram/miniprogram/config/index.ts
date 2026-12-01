/**
 * config.ts —— 全局配置
 * 存放接口地址、微信 AppId 等配置。开发阶段连本地后端，请在开发者工具勾选「不校验合法域名」。
 */

/** 后端接口基础地址 */
export const BASE_URL = 'http://localhost:8000/api';

/** 接口请求超时时间（毫秒） */
export const REQUEST_TIMEOUT = 10000;

/** token 在本地存储中的键名 */
export const TOKEN_KEY = 'by_token';

/** 用户信息在本地存储中的键名 */
export const USER_KEY = 'by_user';

/** 登录页路径（未登录时跳转） */
export const LOGIN_PAGE = '/pages/login/index/index';

/** 食堂首页路径（登录成功后跳转） */
export const HOME_PAGE = '/pages/canteen/home/index';

/** 首次登录完善信息页路径 */
export const BIND_INFO_PAGE = '/pages/profile/bind-info/index';

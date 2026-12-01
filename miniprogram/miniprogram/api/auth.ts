/**
 * api/auth.ts —— 认证接口
 * 对应 doc/API接口文档.md 第 1 节。
 */

import { post, get } from '../utils/request';
import type { User } from '../types/index';

/** 登录响应 */
export interface LoginResult {
  token: string;
  user: User;
  isFirstLogin: boolean;
}

/** 微信登录并绑定手机号（silent=true 时由调用方自行处理错误提示） */
export const wxLogin = (code: string, phone: string, silent = false): Promise<LoginResult> =>
  post<LoginResult>('/auth/wx-login', { code, phone }, { silent });

/** 获取当前用户 */
export const getMe = (): Promise<User> => get<User>('/auth/me');

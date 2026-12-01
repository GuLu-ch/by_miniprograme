/**
 * auth.ts —— 登录态管理
 * 负责 token 与用户信息的本地读写，以及登录态判断。
 */

import { TOKEN_KEY, USER_KEY } from '../config/index';
import type { User } from '../types/index';

/** 保存 token */
export const setToken = (token: string): void => {
  wx.setStorageSync(TOKEN_KEY, token);
};

/** 读取 token，不存在时返回空字符串 */
export const getToken = (): string => {
  return (wx.getStorageSync(TOKEN_KEY) as string) || '';
};

/** 清除 token */
export const removeToken = (): void => {
  wx.removeStorageSync(TOKEN_KEY);
};

/** 保存用户信息 */
export const setUser = (user: User): void => {
  wx.setStorageSync(USER_KEY, user);
};

/** 读取用户信息，不存在时返回 null */
export const getUser = (): User | null => {
  return (wx.getStorageSync(USER_KEY) as User) || null;
};

/** 清除用户信息 */
export const removeUser = (): void => {
  wx.removeStorageSync(USER_KEY);
};

/** 是否已登录（本地存在 token） */
export const isLoggedIn = (): boolean => {
  return getToken() !== '';
};

/** 退出登录：清空本地登录态 */
export const logout = (): void => {
  removeToken();
  removeUser();
};

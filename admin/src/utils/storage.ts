import { ADMIN_TOKEN_KEY, ADMIN_USER_KEY } from '@/constants/storage';
import type { AuthUser } from '@/types/auth';

/** 安全读取 localStorage，隐私模式或禁用存储时返回 null。 */
const read = (key: string): string | null => {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
};

/** 安全写入 localStorage，存储失败不影响主流程。 */
const write = (key: string, value: string): void => {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // 本地存储不可用时仅保留内存态
  }
};

/** 安全删除 localStorage。 */
const remove = (key: string): void => {
  try {
    window.localStorage.removeItem(key);
  } catch {
    // 忽略存储异常
  }
};

/** 读取 token。 */
export const getToken = (): string => read(ADMIN_TOKEN_KEY) ?? '';

/** 保存 token。 */
export const setToken = (token: string): void => {
  write(ADMIN_TOKEN_KEY, token);
};

/** 删除 token。 */
export const removeToken = (): void => remove(ADMIN_TOKEN_KEY);

/** 读取缓存的用户信息，解析失败时清理脏数据。 */
export const getStoredUser = (): AuthUser | null => {
  const raw = read(ADMIN_USER_KEY);
  if (!raw) return null;

  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    remove(ADMIN_USER_KEY);
    return null;
  }
};

/** 保存用户信息。 */
export const setStoredUser = (user: AuthUser): void => {
  write(ADMIN_USER_KEY, JSON.stringify(user));
};

/** 删除用户信息。 */
export const removeStoredUser = (): void => remove(ADMIN_USER_KEY);

/** 清空全部管理端登录态。 */
export const clearAuthStorage = (): void => {
  removeToken();
  removeStoredUser();
};

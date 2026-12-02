import type { AuthUser, LoginResult } from '@/types/auth';
import { post, request } from '../request';

/** 后台账号密码登录；登录失败由页面内联展示，不额外弹窗。 */
export const fetchAdminLogin = (account: string, password: string): Promise<LoginResult> =>
  post<LoginResult>('/auth/admin-login', { account, password }, { showError: false });

/** 获取当前登录用户，用于刷新页面后恢复会话。 */
export const fetchCurrentUser = (): Promise<AuthUser> => request<AuthUser>({ url: '/auth/me', method: 'GET' });

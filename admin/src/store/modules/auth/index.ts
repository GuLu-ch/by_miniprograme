import { computed, ref } from 'vue';
import { defineStore } from 'pinia';
import { fetchAdminLogin, fetchCurrentUser } from '@/service/api';
import { resetUnauthorizedState } from '@/service/request';
import type { AuthUser } from '@/types/auth';
import {
  clearAuthStorage,
  getStoredUser,
  getToken,
  setStoredUser,
  setToken
} from '@/utils/storage';

/** 管理端登录态与用户信息。 */
export const useAuthStore = defineStore('auth', () => {
  const token = ref(getToken());
  const userInfo = ref<AuthUser | null>(getStoredUser());
  const loginLoading = ref(false);
  /** 本次页面会话是否已向后端校验过 token */
  const initialized = ref(false);

  const isLogin = computed(() => Boolean(token.value));

  /** 登录成功后写入本地存储与响应式状态。 */
  const applyLogin = (loginToken: string, user: AuthUser): void => {
    setToken(loginToken);
    setStoredUser(user);
    token.value = loginToken;
    userInfo.value = user;
    initialized.value = true;
    resetUnauthorizedState();
  };

  /** 后台账号密码登录。失败时保持当前状态不变。 */
  const login = async (account: string, password: string): Promise<AuthUser> => {
    loginLoading.value = true;
    try {
      const result = await fetchAdminLogin(account, password);
      applyLogin(result.token, result.user);
      return result.user;
    } finally {
      loginLoading.value = false;
    }
  };

  /** 刷新页面后用本地 token 拉取最新用户信息。 */
  const initUserInfo = async (): Promise<boolean> => {
    const currentToken = getToken();
    if (!currentToken) {
      resetAuth();
      return false;
    }

    token.value = currentToken;
    try {
      const user = await fetchCurrentUser();
      userInfo.value = user;
      setStoredUser(user);
      initialized.value = true;
      return true;
    } catch {
      resetAuth();
      return false;
    }
  };

  /** 清空登录态；跳转由页面或路由守卫负责。 */
  function resetAuth(): void {
    clearAuthStorage();
    token.value = '';
    userInfo.value = null;
    loginLoading.value = false;
    initialized.value = false;
  }

  return {
    token,
    userInfo,
    loginLoading,
    initialized,
    isLogin,
    login,
    initUserInfo,
    resetAuth
  };
});

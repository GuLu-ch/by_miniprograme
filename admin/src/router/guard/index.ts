import type { Router } from 'vue-router';
import { useAuthStore } from '@/store/modules/auth';

/** 登录页地址的 redirect 只允许站内绝对路径，避免开放重定向。 */
export const getSafeRedirect = (value: unknown): string => {
  if (typeof value !== 'string') return '/home';
  if (!value.startsWith('/') || value.startsWith('//')) return '/home';
  return value;
};

/** 注册登录校验、角色校验和页面标题守卫。 */
export function createRouterGuard(router: Router): void {
  router.beforeEach(async (to) => {
    const authStore = useAuthStore();
    const requiresAuth = to.meta.requiresAuth !== false;

    if (to.name === 'login') {
      if (!authStore.isLogin) return true;

      // 本地有 token 时先验证，避免过期 token 在登录页与首页之间来回跳转
      if (!authStore.initialized) {
        const valid = await authStore.initUserInfo();
        return valid ? { name: 'home' } : true;
      }

      return { name: 'home' };
    }

    if (!requiresAuth) {
      return true;
    }

    if (!authStore.isLogin) {
      return {
        name: 'login',
        query: to.fullPath === '/' ? {} : { redirect: to.fullPath }
      };
    }

    // 本地缓存的用户信息不能证明 token 仍有效；本次会话首次进入时必须向后端校验
    if (!authStore.initialized) {
      const valid = await authStore.initUserInfo();
      if (!valid) {
        return {
          name: 'login',
          query: { redirect: to.fullPath }
        };
      }
    }

    const allowedRoles = to.meta.roles;
    const role = authStore.userInfo?.role;
    if (allowedRoles?.length && role && !allowedRoles.includes(role)) {
      return { name: 'forbidden' };
    }

    return true;
  });

  router.afterEach((to) => {
    const appTitle = import.meta.env.VITE_APP_TITLE || '博涯小程序管理后台';
    document.title = to.meta.title ? `${to.meta.title} - ${appTitle}` : appTitle;
    window.$loadingBar?.finish();
  });

  router.onError(() => {
    window.$loadingBar?.error();
  });

  router.beforeResolve(() => {
    window.$loadingBar?.start();
  });
}

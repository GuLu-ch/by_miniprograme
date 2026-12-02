import type { UserRole } from '@/types/auth';

declare module 'vue-router' {
  interface RouteMeta {
    /** 浏览器标题 */
    title: string;
    /** 是否需要登录，默认 true */
    requiresAuth?: boolean;
    /** 允许访问的角色，未配置表示任意已登录后台账号 */
    roles?: UserRole[];
  }
}

export {};

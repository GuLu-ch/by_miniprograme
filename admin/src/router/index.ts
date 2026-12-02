import { createRouter, createWebHistory } from 'vue-router';
import { createRouterGuard } from './guard';
import { routes } from './routes';

/** 管理端路由实例。 */
export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: () => ({ top: 0 })
});

createRouterGuard(router);

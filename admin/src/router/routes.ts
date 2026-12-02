import type { RouteRecordRaw } from 'vue-router';
import BaseLayout from '@/layouts/base-layout/index.vue';

/** 管理端路由。 */
export const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/login/index.vue'),
    meta: { title: '登录', requiresAuth: false }
  },
  {
    path: '/',
    component: BaseLayout,
    redirect: '/home',
    meta: { title: '管理后台', requiresAuth: true },
    children: [
      {
        path: 'home',
        name: 'home',
        component: () => import('@/views/home/index.vue'),
        meta: { title: '首页', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'employees',
        name: 'employees',
        component: () => import('@/views/employees/index.vue'),
        meta: { title: '员工管理', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'departments',
        name: 'departments',
        component: () => import('@/views/departments/index.vue'),
        meta: { title: '部门管理', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'canteen',
        name: 'canteen',
        component: () => import('@/views/canteen/index.vue'),
        meta: { title: '食堂概览', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/dishes',
        name: 'canteen-dishes',
        component: () => import('@/views/canteen/dishes/index.vue'),
        meta: { title: '菜品库', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/menus',
        name: 'canteen-menus',
        component: () => import('@/views/canteen/menus/index.vue'),
        meta: { title: '菜单管理', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/stats',
        name: 'canteen-stats',
        component: () => import('@/views/canteen/stats/index.vue'),
        meta: { title: '就餐统计', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/feedback',
        name: 'canteen-feedback',
        component: () => import('@/views/canteen/feedback/index.vue'),
        meta: { title: '意见反馈', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/reviews',
        name: 'canteen-reviews',
        component: () => import('@/views/canteen/reviews/index.vue'),
        meta: { title: '评价与投票', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/wishes',
        name: 'canteen-wishes',
        component: () => import('@/views/canteen/wishes/index.vue'),
        meta: { title: '心愿菜单', requiresAuth: true, roles: ['admin', 'chef'] }
      },
      {
        path: 'canteen/settings',
        name: 'canteen-settings',
        component: () => import('@/views/canteen/settings/index.vue'),
        meta: { title: '食堂设置', requiresAuth: true, roles: ['admin'] }
      }
    ]
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('@/views/error/403.vue'),
    meta: { title: '无权访问', requiresAuth: false }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/error/404.vue'),
    meta: { title: '页面不存在', requiresAuth: false }
  }
];

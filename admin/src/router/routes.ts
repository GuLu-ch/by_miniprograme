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
        meta: { title: '食堂管理', requiresAuth: true, roles: ['admin', 'chef'] }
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

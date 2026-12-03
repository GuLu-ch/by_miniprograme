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
        path: 'checkin/exercise',
        name: 'checkin-exercise',
        component: () => import('@/views/checkin/exercise/index.vue'),
        meta: { title: '运动打卡', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'checkin/quarterly',
        name: 'checkin-quarterly',
        component: () => import('@/views/checkin/quarterly/index.vue'),
        meta: { title: '季度任务', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'checkin/certificates',
        name: 'checkin-certificates',
        component: () => import('@/views/checkin/certificates/index.vue'),
        meta: { title: '证书审核', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'checkin/leaves',
        name: 'checkin-leaves',
        component: () => import('@/views/checkin/leaves/index.vue'),
        meta: { title: '请假审核', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'checkin/sport-types',
        name: 'checkin-sport-types',
        component: () => import('@/views/checkin/sport-types/index.vue'),
        meta: { title: '运动项目', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('@/views/settings/index.vue'),
        meta: { title: '总体设置', requiresAuth: true, roles: ['admin'] }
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

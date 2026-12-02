import type { UserRole } from '@/types/auth';

/** 侧边栏菜单项 */
export interface AdminMenuItem {
  /** 对应路由 name */
  routeName: string;
  label: string;
  icon: string;
  /** 菜单说明，工作台导航使用 */
  description: string;
  roles: UserRole[];
}

/** 全量菜单；实际展示时按当前角色过滤。 */
export const ADMIN_MENU: AdminMenuItem[] = [
  {
    routeName: 'home',
    label: '首页',
    icon: 'home',
    description: '查看工作台概览与快捷入口',
    roles: ['admin', 'chef']
  },
  {
    routeName: 'employees',
    label: '员工管理',
    icon: 'users',
    description: '维护员工账号、角色与部门归属',
    roles: ['admin']
  },
  {
    routeName: 'departments',
    label: '部门管理',
    icon: 'building',
    description: '维护组织架构与部门信息',
    roles: ['admin']
  },
  {
    routeName: 'canteen',
    label: '食堂管理',
    icon: 'canteen',
    description: '进入菜单、预约与评价工作区',
    roles: ['admin', 'chef']
  }
];

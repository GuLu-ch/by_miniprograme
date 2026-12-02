import type { UserRole } from '@/types/auth';

/** 侧边栏菜单项 */
export interface AdminMenuItem {
  /** 对应路由 name */
  routeName: string;
  label: string;
  icon: string;
  roles: UserRole[];
}

/** 侧边栏分组 */
export interface AdminMenuSection {
  title: string;
  items: AdminMenuItem[];
}

/** 全量菜单；实际展示时按当前角色过滤。 */
export const ADMIN_MENU: AdminMenuSection[] = [
  {
    title: '工作台',
    items: [{ routeName: 'home', label: '首页', icon: 'home', roles: ['admin', 'chef'] }]
  },
  {
    title: '组织管理',
    items: [
      { routeName: 'employees', label: '员工管理', icon: 'users', roles: ['admin'] },
      { routeName: 'departments', label: '部门管理', icon: 'building', roles: ['admin'] }
    ]
  },
  {
    title: '食堂管理',
    items: [{ routeName: 'canteen', label: '食堂管理', icon: 'canteen', roles: ['admin', 'chef'] }]
  }
];

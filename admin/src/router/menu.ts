import type { UserRole } from '@/types/auth';

/** 侧边栏菜单项 */
export interface AdminMenuItem {
  /** NMenu 使用的唯一 key */
  key: string;
  label: string;
  icon: string;
  /** 菜单说明，工作台导航使用 */
  description: string;
  /** 可跳转路由 name；分组节点仅用于面包屑跳转 */
  routeName?: string;
  roles: UserRole[];
  children?: AdminMenuItem[];
}

/** 全量菜单；实际展示时按当前角色递归过滤。 */
export const ADMIN_MENU: AdminMenuItem[] = [
  {
    key: 'home',
    routeName: 'home',
    label: '首页',
    icon: 'home',
    description: '查看工作台概览与快捷入口',
    roles: ['admin', 'chef']
  },
  {
    key: 'employees',
    routeName: 'employees',
    label: '员工管理',
    icon: 'users',
    description: '维护员工账号、角色与部门归属',
    roles: ['admin']
  },
  {
    key: 'departments',
    routeName: 'departments',
    label: '部门管理',
    icon: 'building',
    description: '维护组织架构与部门信息',
    roles: ['admin']
  },
  {
    key: 'canteen-group',
    routeName: 'canteen',
    label: '食堂管理',
    icon: 'canteen',
    description: '菜品、菜单、预约与评价工作区',
    roles: ['admin', 'chef'],
    children: [
      {
        key: 'canteen',
        routeName: 'canteen',
        label: '食堂概览',
        icon: 'canteen',
        description: '食堂运营数据与功能入口',
        roles: ['admin', 'chef']
      },
      {
        key: 'canteen-menus',
        routeName: 'canteen-menus',
        label: '菜单管理',
        icon: 'calendar',
        description: '按周排菜、直接在菜单里维护菜品',
        roles: ['admin', 'chef']
      },
      {
        key: 'canteen-stats',
        routeName: 'canteen-stats',
        label: '就餐统计',
        icon: 'stats',
        description: '每周、每天各餐预约人数',
        roles: ['admin', 'chef']
      },
      {
        key: 'canteen-feedback',
        routeName: 'canteen-feedback',
        label: '意见反馈',
        icon: 'message',
        description: '查看匿名反馈并标记处理',
        roles: ['admin', 'chef']
      },
      {
        key: 'canteen-reviews',
        routeName: 'canteen-reviews',
        label: '评价与投票',
        icon: 'star',
        description: '餐次评分、低分原因与菜品投票',
        roles: ['admin', 'chef']
      },
      {
        key: 'canteen-wishes',
        routeName: 'canteen-wishes',
        label: '心愿菜单',
        icon: 'heart',
        description: '查看员工想吃并标记采纳',
        roles: ['admin', 'chef']
      }
    ]
  },
  {
    key: 'checkin-group',
    label: '打卡管理',
    icon: 'check-circle',
    description: '运动任务、季度任务、证书与请假审核',
    roles: ['admin'],
    children: [
      {
        key: 'checkin-exercise',
        routeName: 'checkin-exercise',
        label: '运动打卡',
        icon: 'stats',
        description: '发布运动任务并审核打卡记录',
        roles: ['admin']
      },
      {
        key: 'checkin-quarterly',
        routeName: 'checkin-quarterly',
        label: '季度任务',
        icon: 'calendar',
        description: '发布季度任务并审核任务打卡',
        roles: ['admin']
      },
      {
        key: 'checkin-certificates',
        routeName: 'checkin-certificates',
        label: '证书审核',
        icon: 'shield',
        description: '审核员工提交的从业证书',
        roles: ['admin']
      },
      {
        key: 'checkin-leaves',
        routeName: 'checkin-leaves',
        label: '请假审核',
        icon: 'user',
        description: '审核女性员工的运动请假',
        roles: ['admin']
      },
      {
        key: 'checkin-sport-types',
        routeName: 'checkin-sport-types',
        label: '运动项目',
        icon: 'settings',
        description: '维护员工打卡可选的运动项目',
        roles: ['admin']
      }
    ]
  },
  {
    key: 'settings',
    routeName: 'settings',
    label: '总体设置',
    icon: 'settings',
    description: '预约规则与供餐时间配置',
    roles: ['admin']
  }
];

/** 按角色递归过滤菜单，空分组自动隐藏。 */
export function filterMenuByRole(items: AdminMenuItem[], role: UserRole): AdminMenuItem[] {
  return items.reduce<AdminMenuItem[]>((result, item) => {
    if (!item.roles.includes(role)) return result;

    if (item.children?.length) {
      const children = filterMenuByRole(item.children, role);
      if (!children.length) return result;
      result.push({ ...item, children });
      return result;
    }

    result.push(item);
    return result;
  }, []);
}

/** 查找某路由在菜单树中的完整路径（含分组）。 */
export function findMenuPath(routeName: string, items: AdminMenuItem[] = ADMIN_MENU): AdminMenuItem[] {
  for (const item of items) {
    if (item.routeName === routeName) {
      return [item];
    }
    if (item.children?.length) {
      const childPath = findMenuPath(routeName, item.children);
      if (childPath.length) {
        return [item, ...childPath];
      }
    }
  }
  return [];
}

/** 查找单个叶子菜单项，用于 tab 图标等。 */
export function findMenuItem(routeName: string): AdminMenuItem | undefined {
  const path = findMenuPath(routeName);
  return path.length ? path[path.length - 1] : undefined;
}

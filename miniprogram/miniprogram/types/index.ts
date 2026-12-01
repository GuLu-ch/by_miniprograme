/**
 * types/index.ts —— 类型定义
 * 镜像后端枚举（doc/数据库设计.md 第 6 节）与主要实体，供全端共用。
 */

// ===== 枚举 =====

/** 用户角色 */
export type UserRole = 'admin' | 'staff' | 'chef';

/** 餐次类型 */
export type MealType = 'breakfast' | 'lunch' | 'dinner';

/** 性别 */
export type Gender = 'male' | 'female';

/** 季度任务类型：地点 / 运动 / 德艺 */
export type TaskType = 'location' | 'sport' | 'art';

/** 审核状态 */
export type ReviewStatus = 'pending' | 'approved' | 'rejected';

/** 预约状态 */
export type ReservationStatus = 'booked' | 'cancelled';

/** 反馈状态 */
export type FeedbackStatus = 'pending' | 'read' | 'resolved';

/** 心愿菜单状态 */
export type WishStatus = 'pending' | 'read' | 'adopted' | 'rejected';

/** 时间段 */
/** 时间段（已改为开始/结束小时，保留类型供其他模块使用） */
export type TimeSlot = 'morning' | 'afternoon' | 'evening';

// ===== 实体 =====

/** 部门 */
export interface Department {
  id: number;
  name: string;
}

/** 用户 */
export interface User {
  id: number;
  name: string;
  phone: string;
  role: UserRole;
  gender: Gender | null;
  avatarUrl: string;
  departments: Department[];
}

/** 菜品 */
export interface Dish {
  id: number;
  name: string;
  category: string | null;
  imageUrl: string | null;
}

/** 某餐次菜单及预约状态（用于周菜单与次日菜单） */
export interface MealMenu {
  menuId: number;
  dishes: Dish[];
  /** 当前用户是否已预约 */
  reserved: boolean;
  /** 预约截止时间 */
  deadline: string;
  /** 是否已过截止时间 */
  deadlinePassed: boolean;
}

/** 周菜单中的一天 */
export interface MenuDay {
  date: string;
  /** 周几：1–5 */
  weekday: number;
  meals: Partial<Record<MealType, MealMenu | null>>;
}

/** 周菜单响应（用起始日期表示一周） */
export interface WeeklyMenu {
  startDate: string;
  days: MenuDay[];
}

/** 次日菜单响应 */
export interface NextDayMenu {
  date: string;
  weekday: number;
  meals: Partial<Record<MealType, MealMenu | null>>;
}

/** 预约记录 */
export interface ReservationRecord {
  id: number;
  date: string;
  mealType: MealType;
  dishes: string[];
  status: ReservationStatus;
  createdAt: string;
}

/** 反馈 */
export interface Feedback {
  id: number;
  content: string;
  status: FeedbackStatus;
  createdAt: string;
}

/** 心愿菜单 */
export interface Wish {
  id: number;
  dishName: string;
  reason: string | null;
  status: WishStatus;
  createdAt: string;
}

/** 投票记录（按周，一周内同一道菜只计一票） */
export interface VoteRecord {
  weekStart: string;
  dishIds: number[];
  dishes: string[];
}

/** 运动打卡 */
export interface ExerciseCheckin {
  id: number;
  sportType: string;
  checkinDate: string;
  startHour: number;
  endHour: number;
  calories: number | null;
  distanceKm: number | null;
  imageUrls: string[];
  status: ReviewStatus;
  rejectReason: string | null;
}

/** 季度任务 */
export interface QuarterlyTask {
  id: number;
  title: string;
  taskType: TaskType;
  month: string;
  description: string | null;
  targetValue: number | null;
  startDate: string;
  endDate: string;
}

/** 证书 */
export interface Certificate {
  id: number;
  certificateName: string;
  imageUrls: string[];
  issuedDate: string | null;
  issuer: string | null;
  status: ReviewStatus;
  rejectReason: string | null;
}

/** 口味偏好 */
export interface TastePreference {
  preference: string[];
  taboo: string[];
}

/** 分页响应 */
export interface PageResult<T> {
  total: number;
  list: T[];
}

/**
 * 小程序自定义事件
 * 官方 CustomEvent 的 detail 固定为 IAnyObject，这里收窄为指定类型，避免页面中写 as unknown as。
 */
export type DetailEvent<T> = WechatMiniprogram.CustomEvent & { detail: T };

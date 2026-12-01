/**
 * api/canteen.ts —— 食堂接口
 * 对应 doc/API接口文档.md 第 5 节。
 */

import { get, post, put } from '../utils/request';
import type {
  Dish,
  Feedback,
  NextDayMenu,
  ReservationRecord,
  TastePreference,
  VoteRecord,
  WeeklyMenu,
  Wish,
} from '../types/index';

/** 批量预约响应 */
export interface BatchReservationResult {
  success: number[];
  failed: { menuId: number; code: number }[];
}

/** 按周查询菜单（传该周任意一天） */
export const getWeeklyMenu = (startDate: string): Promise<WeeklyMenu> =>
  get<WeeklyMenu>('/menus/weekly', { query: { startDate } });

/** 次日菜单（首页） */
export const getNextDayMenu = (): Promise<NextDayMenu> => get<NextDayMenu>('/menus/next-day');

/** 菜品列表 */
export const getDishes = (keyword?: string): Promise<Dish[]> =>
  get<Dish[]>('/dishes', { query: { keyword } });

/** 预约 / 取消预约 */
export const reserveMeal = (menuId: number, action: 'book' | 'cancel'): Promise<void> =>
  post<void>('/reservations', { menuId, action });

/** 批量预约 */
export const reserveMealsBatch = (menuIds: number[]): Promise<BatchReservationResult> =>
  post<BatchReservationResult>('/reservations/batch', { menuIds });

/** 我的预约记录 */
export const getMyReservations = (page = 1, pageSize = 20): Promise<{ total: number; list: ReservationRecord[] }> =>
  get('/reservations/mine', { query: { page, pageSize } });

/** 提交意见反馈（匿名） */
export const submitFeedback = (content: string): Promise<void> => post<void>('/feedback', { content });

/** 口味偏好（员工侧，供我的页面使用） */
export const getMyTaste = (): Promise<TastePreference> => get<TastePreference>('/users/me/taste');

/** 保存口味偏好 */
export const saveMyTaste = (preference: string[], taboo: string[]): Promise<void> =>
  put<void>('/users/me/taste', { preference, taboo });

/** 我的反馈记录 */
export const getMyFeedbacks = (): Promise<Feedback[]> => get<Feedback[]>('/feedback/mine');

/** 提交餐次评价 */
export const submitRating = (menuId: number, rating: number, reason?: string): Promise<void> =>
  post<void>('/ratings', { menuId, rating, reason });

/** 可评价餐次 */
export interface RateableMeal {
  menuId: number;
  date: string;
  mealType: string;
}
export const getRateableMeals = (): Promise<RateableMeal[]> => get<RateableMeal[]>('/ratings/available');

/** 评价总览中的某一餐 */
export interface RatingMeal {
  menuId: number;
  dishes: string[];
  finished: boolean;
  rated: boolean;
  rating: number | null;
  reason: string | null;
}

/** 评价总览中的一天 */
export interface RatingDay {
  date: string;
  weekday: number;
  meals: Record<string, RatingMeal | null>;
}

/** 最近 N 天的评价总览 */
export const getRatingsOverview = (days = 7): Promise<RatingDay[]> =>
  get<RatingDay[]>('/ratings/overview', { query: { days } });

/** 后台评价统计（厨师/管理员） */
export interface RatingStat {
  menuId: number;
  date: string;
  mealType: string;
  dishes: string[];
  ratingCount: number;
  averageRating: number | null;
  lowScoreCount: number;
  reasons: { rating: number; reason: string }[];
}

export const getRatingStats = (startDate: string): Promise<RatingStat[]> =>
  get<RatingStat[]>('/ratings/stats', { query: { startDate } });

/** 提交某一周的菜品投票（按周覆盖，同一道菜一周只计一票） */
export const submitVotes = (startDate: string, dishIds: number[]): Promise<void> =>
  post<void>('/votes', { startDate, dishIds });

/** 我的投票记录（按周，可传某周任意一天筛选） */
export const getMyVotes = (startDate?: string): Promise<VoteRecord[]> =>
  get<VoteRecord[]>('/votes/mine', { query: { startDate } });

/** 投票面板中的某一餐 */
export interface VoteBoardMeal {
  finished: boolean;
  dishes: Dish[];
}

/** 投票面板中的一天 */
export interface VoteBoardDay {
  date: string;
  weekday: number;
  votedDishIds: number[];
  meals: Record<string, VoteBoardMeal | null>;
}

/** 本周投票面板（含是否已就餐、已投菜品） */
export const getVoteBoard = (startDate?: string): Promise<VoteBoardDay[]> =>
  get<VoteBoardDay[]>('/votes/board', { query: { startDate } });

/** 提交心愿菜单 */
export const submitWish = (dishName: string, reason?: string): Promise<void> =>
  post<void>('/wishes', { dishName, reason });

/** 我的心愿 */
export const getMyWishes = (): Promise<Wish[]> => get<Wish[]>('/wishes/mine');

/** 更新口味偏好 */
export const updateTaste = (preference: string[], taboo: string[]): Promise<void> =>
  put<void>('/users/me/taste', { preference, taboo });

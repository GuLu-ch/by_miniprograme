import { del, downloadFile, get, post, put } from '../request';

/** 菜品 */
export interface Dish {
  id: number;
  name: string;
  category: string | null;
  imageUrl: string | null;
}

export interface DishPayload {
  name: string;
  category?: string | null;
  imageUrl?: string | null;
}

/** 餐次 */
export type CanteenMealType = 'breakfast' | 'lunch' | 'dinner';

export interface MealMenu {
  menuId: number;
  dishes: Dish[];
  reserved: boolean;
  deadline: string;
  deadlinePassed: boolean;
}

export interface MenuDay {
  date: string;
  weekday: number;
  meals: Record<CanteenMealType, MealMenu | null>;
}

export interface WeeklyMenu {
  startDate: string;
  days: MenuDay[];
}

export interface ImportMenuResult {
  created: number;
  updated: number;
  skipped: number;
}

/** 每日就餐统计 */
export interface ReservationStat {
  date: string;
  breakfast: number;
  lunch: number;
  dinner: number;
}

/** 反馈状态 */
export type FeedbackStatus = 'pending' | 'read' | 'resolved';

export interface Feedback {
  id: number;
  content: string;
  status: FeedbackStatus;
  createdAt: string;
}

export interface FeedbackList {
  total: number;
  list: Feedback[];
}

export interface FeedbackQuery {
  page: number;
  pageSize: number;
  status?: FeedbackStatus;
  keyword?: string;
}

/** 评价统计 */
export interface RatingReason {
  rating: number;
  reason: string;
}

export interface RatingStat {
  menuId: number;
  date: string;
  mealType: CanteenMealType;
  dishes: string[];
  ratingCount: number;
  averageRating: number | null;
  lowScoreCount: number;
  reasons: RatingReason[];
}

/** 投票统计 */
export interface VoteStat {
  dishId: number;
  dishName: string;
  count: number;
}

/** 心愿菜单状态 */
export type WishStatus = 'pending' | 'read' | 'adopted' | 'rejected';

export interface Wish {
  id: number;
  dishName: string;
  reason: string | null;
  status: WishStatus;
  createdAt: string;
  userName: string;
}

export interface WishList {
  total: number;
  list: Wish[];
}

export interface WishQuery {
  page: number;
  pageSize: number;
  status?: WishStatus;
  keyword?: string;
}

/** 系统设置 */
export interface SettingItem {
  key: string;
  value: string;
}

// ===== 菜品库 =====

export const fetchDishes = (keyword?: string): Promise<Dish[]> =>
  get<Dish[]>('/dishes', { params: { keyword: keyword || undefined } });

export const createDish = (payload: DishPayload): Promise<{ id: number }> =>
  post<{ id: number }>('/dishes', payload);

export const updateDish = (id: number, payload: DishPayload): Promise<void> =>
  put<void>(`/dishes/${id}`, payload);

export const deleteDish = (id: number): Promise<void> => del<void>(`/dishes/${id}`);

// ===== 菜单 =====

export const fetchWeeklyMenu = (startDate: string): Promise<WeeklyMenu> =>
  get<WeeklyMenu>('/menus/weekly', { params: { startDate } });

export const saveDailyMenu = (
  date: string,
  mealType: CanteenMealType,
  dishIds: number[]
): Promise<void> => put<void>('/menus/daily', { date, mealType, dishIds });

export const exportMenus = (startDate: string): Promise<Blob> =>
  downloadFile('/menus/export', { params: { startDate } });

export const importMenus = (startDate: string, file: File): Promise<ImportMenuResult> => {
  const formData = new FormData();
  formData.append('file', file);
  return post<ImportMenuResult>('/menus/import', formData, {
    params: { startDate },
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

// ===== 就餐统计 =====

export const fetchReservationStats = (startDate: string): Promise<ReservationStat[]> =>
  get<ReservationStat[]>('/reservations/stats', { params: { startDate } });

// ===== 反馈 =====

export const fetchFeedbackList = (query: FeedbackQuery): Promise<FeedbackList> =>
  get<FeedbackList>('/feedback', {
    params: {
      page: query.page,
      pageSize: query.pageSize,
      status: query.status || undefined,
      keyword: query.keyword?.trim() || undefined
    }
  });

export const updateFeedbackStatus = (id: number, status: FeedbackStatus): Promise<void> =>
  put<void>(`/feedback/${id}`, { status });

// ===== 评价与投票统计 =====

export const fetchRatingStats = (startDate: string): Promise<RatingStat[]> =>
  get<RatingStat[]>('/ratings/stats', { params: { startDate } });

export const fetchVoteStats = (startDate: string): Promise<VoteStat[]> =>
  get<VoteStat[]>('/votes/stats', { params: { startDate } });

// ===== 心愿菜单 =====

export const fetchWishList = (query: WishQuery): Promise<WishList> =>
  get<WishList>('/wishes', {
    params: {
      page: query.page,
      pageSize: query.pageSize,
      status: query.status || undefined,
      keyword: query.keyword?.trim() || undefined
    }
  });

export const updateWishStatus = (id: number, status: WishStatus): Promise<void> =>
  put<void>(`/wishes/${id}`, { status });

// ===== 食堂设置 =====

export const fetchSettings = (): Promise<SettingItem[]> => get<SettingItem[]>('/settings');

export const updateSettings = (items: SettingItem[]): Promise<void> =>
  put<void>('/settings', items);

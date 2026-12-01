import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/home/index.ts —— 食堂首页
 * 展示次日（周末顺延到周一）的三餐菜单，支持直接预约，并可点入菜单页查看该日详情。
 */

import { getNextDayMenu, reserveMeal } from '../../../api/canteen';
import { confirm, info, success } from '../../../utils/toast';
import { ensureSettings, getMealTime } from '../../../utils/settings';
import {
  formatDate,
  formatDateLabel,
  formatMonthDay,
  formatTimeHM,
  MEAL_NAMES,
  parseDateTime,
} from '../../../utils/date';
import type { MealType } from '../../../types/index';

/** 三餐展示顺序 */
const MEAL_ORDER: MealType[] = ['breakfast', 'lunch', 'dinner'];

/** 餐次短名（用于色卡左侧徽标） */
const MEAL_BADGES: Record<string, string> = {
  breakfast: '早',
  lunch: '午',
  dinner: '晚',
};

interface MealView {
  type: MealType;
  name: string;
  badge: string;
  time: string;
  dishes: string[];
  reserved: boolean;
  empty: boolean;
  passed: boolean;
  menuId: number;
  deadline: string;
  actionText: string;
}

/** 功能入口 */
const ENTRIES = [
  { key: 'menu', icon: 'notes-o', text: '菜单预约', url: '/pages/canteen/menu/index' },
  { key: 'rating', icon: 'star-o', text: '评价投票', url: '/pages/canteen/rating/index' },
  { key: 'feedback', icon: 'comment-o', text: '意见反馈', url: '/pages/canteen/feedback/index' },
  { key: 'wish', icon: 'gift-o', text: '心愿菜单', url: '/pages/canteen/wish/index' },
];

Page({
  data: {
    animOn: false,
    loading: true,
    /** 日期文案，如「12月01日 周二」 */
    dateText: '',
    /** 次日日期（YYYY-MM-DD），用于跳转菜单页 */
    dateIso: '',
    meals: [] as MealView[],
    allEmpty: false,
    /** 截止提示，如「本日 20:00 截止」 */
    deadlineText: '',
    deadlinePassed: false,
    /** 正在预约的餐次 */
    bookingType: '',
    entries: ENTRIES,
  },

  onShow() {
    restartAnim(this);
    this.loadMenu();
  },

  onPullDownRefresh() {
    this.loadMenu().finally(() => wx.stopPullDownRefresh());
  },

  /** 加载次日菜单（silent=true 时不显示骨架屏，用于预约后静默刷新） */
  async loadMenu(silent = false) {
    if (!silent) this.setData({ loading: true });
    try {
      await ensureSettings();
      const data = await getNextDayMenu();

      const meals: MealView[] = MEAL_ORDER.map((type) => {
        const meal = data.meals[type] ?? null;
        const dishes = meal ? meal.dishes.map((dish) => dish.name) : [];
        const reserved = meal ? meal.reserved : false;
        const passed = meal ? meal.deadlinePassed : false;
        const empty = dishes.length === 0;
        return {
          type,
          name: MEAL_NAMES[type],
          badge: MEAL_BADGES[type],
          time: getMealTime(type),
          dishes,
          reserved,
          empty,
          passed,
          menuId: meal ? meal.menuId : 0,
          deadline: meal ? meal.deadline : '',
          actionText: empty ? '暂无' : passed ? '已截止' : reserved ? '取消' : '预约',
        };
      });

      const firstMeal = MEAL_ORDER.map((type) => data.meals[type]).find((meal) => !!meal);
      let deadlineText = '';
      let deadlinePassed = false;
      if (firstMeal) {
        const deadlineDate = parseDateTime(firstMeal.deadline);
        const isToday = formatDate(deadlineDate) === formatDate(new Date());
        const prefix = isToday ? '本日' : formatMonthDay(deadlineDate);
        deadlineText = `${prefix} ${formatTimeHM(firstMeal.deadline)} 截止`;
        deadlinePassed = firstMeal.deadlinePassed;
      }

      this.setData({
        dateText: formatDateLabel(data.date),
        dateIso: data.date,
        meals,
        allEmpty: meals.every((meal) => meal.empty),
        deadlineText,
        deadlinePassed,
        loading: false,
      });
    } catch (err) {
      console.warn('加载次日菜单失败', err);
      this.setData({ loading: false });
    }
  },

  /** 快捷预约 / 取消 */
  async onBookMeal(event: WechatMiniprogram.TouchEvent) {
    const { type, menuId, action, deadline } = event.currentTarget.dataset as {
      type: MealType;
      menuId: number;
      action: 'book' | 'cancel';
      deadline: string;
    };
    if (!menuId || this.data.bookingType) return;

    // 页面长时间停留时 deadlinePassed 会过期，点击时按当前时间再判断一次
    if (action === 'book' && deadline && parseDateTime(deadline).getTime() <= Date.now()) {
      info('已过预约截止时间');
      await this.loadMenu(true);
      return;
    }

    if (action === 'cancel') {
      const confirmed = await confirm('确定取消该餐次的预约吗？');
      if (!confirmed) return;
    }

    this.setData({ bookingType: type });
    try {
      await reserveMeal(Number(menuId), action);
      success(action === 'book' ? '预约成功' : '已取消预约');
      await this.loadMenu(true);
    } catch (err) {
      console.warn('预约操作失败', err);
    } finally {
      this.setData({ bookingType: '' });
    }
  },

  /** 点击菜单卡片进入菜单页，定位到次日 */
  onOpenMenu() {
    if (!this.data.dateIso) return;
    wx.navigateTo({ url: `/pages/canteen/menu/index?date=${this.data.dateIso}` });
  },

  /** 功能入口跳转 */
  onEntry(event: WechatMiniprogram.TouchEvent) {
    const { url, key } = event.currentTarget.dataset as { url: string; key: string };
    // 菜单入口同样定位到次日
    if (key === 'menu' && this.data.dateIso) {
      wx.navigateTo({ url: `${url}?date=${this.data.dateIso}` });
      return;
    }
    wx.navigateTo({ url });
  },
});

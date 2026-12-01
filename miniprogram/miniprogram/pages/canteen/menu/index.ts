import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/menu/index.ts —— 查看菜单与就餐预约
 * 一周统一用「该周周一日期」表示，不显示周序号。
 * - 默认定位到今天（周末则定位到下周一）
 * - 支持左右滑动切换日期、跨周
 * - 底部提供「同上一日」「同上周」快捷预约，弹窗确认具体餐次
 */

import { getWeeklyMenu, reserveMeal, reserveMealsBatch } from '../../../api/canteen';
import { confirm, error as toastError, info, success } from '../../../utils/toast';
import { ensureSettings, getMealTime } from '../../../utils/settings';
import {
  formatDate,
  formatDateLabel,
  formatMonthDay,
  formatTimeHM,
  getMonday,
  parseDateTime,
  getNextMealDate,
  getWeekdays,
  isWeekend,
  MEAL_NAMES,
  parseDate,
  weekdayShortCN,
} from '../../../utils/date';
import type { MealType, WeeklyMenu } from '../../../types/index';

const MEAL_ORDER: MealType[] = ['breakfast', 'lunch', 'dinner'];

const WEEK_LABELS: Record<number, string> = { [-1]: '上周', 0: '本周', 1: '下周' };

/** 某周一相对本周的偏移（-1 上周，0 本周，1 下周） */
const weekOffsetLabel = (weekStart: string): number => {
  const currentMonday = getMonday(new Date()).getTime();
  const target = parseDate(weekStart).getTime();
  return Math.round((target - currentMonday) / (7 * 24 * 3600 * 1000));
};

interface MealPanel {
  type: MealType;
  name: string;
  time: string;
  dishes: string[];
  empty: boolean;
  menuId: number;
  reserved: boolean;
  passed: boolean;
  deadline: string;
  deadlineText: string;
  actionText: string;
}

interface DayTab {
  date: string;
  name: string;
  dayNum: string;
  isToday: boolean;
}

Page({
  data: {
    animOn: false,
    loading: true,
    /** 当前周的周一日期 YYYY-MM-DD */
    weekStart: '',
    rangeText: '',
    weekLabel: '',
    days: [] as DayTab[],
    activeIndex: 0,
    meals: [] as MealPanel[],
    weekData: null as WeeklyMenu | null,

    /** 快捷预约确认弹窗 */
    showConfirm: false,
    confirmTitle: '',
    confirmDesc: '',
    confirmMeals: [] as string[],
    confirmLoading: false,
    pendingMenuIds: [] as number[],
  },

  /** 滑动起始坐标 */
  _touchStartX: 0,
  _touchStartY: 0,

  onLoad(options: Record<string, string | undefined>) {
    // 支持从首页带日期进入；默认今天，周末则下周一
    let target: Date;
    if (options.date) {
      target = parseDate(options.date);
    } else {
      const today = new Date();
      target = isWeekend(today) ? getNextMealDate(today) : today;
    }
    const weekdayIndex = Math.min(Math.max((target.getDay() + 6) % 7, 0), 4);
    this.loadWeek(formatDate(getMonday(target)), weekdayIndex);
  },

  onShow() {
    restartAnim(this);
    if (this.data.weekStart) {
      this.loadWeek(this.data.weekStart, this.data.activeIndex);
    }
  },

  onPullDownRefresh() {
    const fallback = formatDate(getMonday(new Date()));
    this.loadWeek(this.data.weekStart || fallback, this.data.activeIndex).finally(() =>
      wx.stopPullDownRefresh()
    );
  },

  /** 加载某一周（weekStart 为该周周一） */
  async loadWeek(weekStart: string, activeIndex = 0) {
    this.setData({ loading: true });
    try {
      await ensureSettings();
      const weekData = await getWeeklyMenu(weekStart);
      const monday = parseDate(weekData.startDate);
      const weekdays = getWeekdays(monday);
      const today = formatDate(new Date());
      const days: DayTab[] = weekdays.map((day) => ({
        date: formatDate(day),
        name: `周${weekdayShortCN(day)}`,
        dayNum: `${day.getDate()}`,
        isToday: formatDate(day) === today,
      }));

      this.setData({
        weekStart: formatDate(monday),
        rangeText: `${formatMonthDay(weekdays[0])} - ${formatMonthDay(weekdays[4])}`,
        weekLabel: WEEK_LABELS[weekOffsetLabel(formatDate(monday))] ?? '',
        days,
        activeIndex,
        weekData,
        loading: false,
      });
      this.renderDay(activeIndex);
    } catch (err) {
      console.warn('加载周菜单失败', err);
      this.setData({ loading: false });
    }
  },

  /** 渲染指定日期的三餐 */
  renderDay(index: number) {
    const weekData = this.data.weekData;
    if (!weekData) return;
    const day = weekData.days[index];
    if (!day) return;

    const meals: MealPanel[] = MEAL_ORDER.map((type) => {
      const meal = day.meals[type] ?? null;
      const dishes = meal ? meal.dishes.map((dish) => dish.name) : [];
      const passed = meal ? meal.deadlinePassed : false;
      const reserved = meal ? meal.reserved : false;
      let actionText = '预约';
      if (passed) actionText = '已截止';
      else if (reserved) actionText = '取消预约';
      return {
        type,
        name: MEAL_NAMES[type],
        time: getMealTime(type),
        dishes,
        empty: dishes.length === 0,
        menuId: meal ? meal.menuId : 0,
        reserved,
        passed,
        deadline: meal ? meal.deadline : '',
        deadlineText: meal
          ? `截止 ${formatMonthDay(parseDateTime(meal.deadline))} ${formatTimeHM(meal.deadline)}`
          : '',
        actionText,
      };
    });

    this.setData({ meals });
  },

  /** 切换到指定日期 */
  onSelectDay(event: WechatMiniprogram.TouchEvent) {
    const index = Number(event.currentTarget.dataset.index);
    if (Number.isNaN(index) || index === this.data.activeIndex) return;
    this.setData({ activeIndex: index });
    this.renderDay(index);
  },

  onPrevWeek() {
    this.shiftWeek(-1);
  },

  onNextWeek() {
    this.shiftWeek(1);
  },

  /** 切换周，保留同样的星期几 */
  shiftWeek(offset: number) {
    const monday = parseDate(this.data.weekStart);
    monday.setDate(monday.getDate() + offset * 7);
    this.loadWeek(formatDate(monday), this.data.activeIndex);
  },

  /** 触摸开始，记录坐标 */
  onTouchStart(event: WechatMiniprogram.TouchEvent) {
    const touch = event.touches[0];
    this._touchStartX = touch.clientX;
    this._touchStartY = touch.clientY;
  },

  /** 触摸结束，判断是否左右滑动 */
  onTouchEnd(event: WechatMiniprogram.TouchEvent) {
    const touch = event.changedTouches[0];
    const deltaX = touch.clientX - this._touchStartX;
    const deltaY = touch.clientY - this._touchStartY;
    if (Math.abs(deltaX) < 60 || Math.abs(deltaX) < Math.abs(deltaY) * 1.5) return;
    this.changeDay(deltaX < 0 ? 1 : -1);
  },

  /** 左右切换日期，跨周时自动切到相邻周 */
  changeDay(delta: number) {
    const nextIndex = this.data.activeIndex + delta;
    if (nextIndex >= 0 && nextIndex <= 4) {
      this.setData({ activeIndex: nextIndex });
      this.renderDay(nextIndex);
      return;
    }
    const monday = parseDate(this.data.weekStart);
    monday.setDate(monday.getDate() + delta * 7);
    this.loadWeek(formatDate(monday), delta > 0 ? 0 : 4);
  },

  /** 单餐预约 / 取消 */
  async onReserve(event: WechatMiniprogram.TouchEvent) {
    const menuId = Number(event.currentTarget.dataset.menuId);
    const action = event.currentTarget.dataset.action as 'book' | 'cancel';
    const deadline = event.currentTarget.dataset.deadline as string;
    if (!menuId) return;

    // 页面跨过截止时刻后，按钮快照可能已过期，提交前重新校验
    if (action === 'book' && deadline && parseDateTime(deadline).getTime() <= Date.now()) {
      info('已过预约截止时间');
      await this.loadWeek(this.data.weekStart, this.data.activeIndex);
      return;
    }

    if (action === 'cancel') {
      const confirmed = await confirm('确定取消该餐次的预约吗？');
      if (!confirmed) return;
    }

    try {
      await reserveMeal(menuId, action);
      success(action === 'book' ? '预约成功' : '已取消预约');
      await this.loadWeek(this.data.weekStart, this.data.activeIndex);
    } catch (err) {
      console.warn('预约操作失败', err);
    }
  },

  /** 同上一日 */
  onSameAsPrevDay() {
    this.prepareSameAs(1);
  },

  /** 同上周 */
  onSameAsPrevWeek() {
    this.prepareSameAs(7);
  },

  /**
   * 复制历史预约：读取「上一日 / 上周同日」已预约的餐次，
   * 映射到当前选中日期，弹窗确认后批量预约。
   */
  async prepareSameAs(daysBack: number) {
    const weekData = this.data.weekData;
    const currentDayTab = this.data.days[this.data.activeIndex];
    if (!weekData || !currentDayTab) return;

    const selectedDate = parseDate(currentDayTab.date);
    const reference = new Date(selectedDate);
    reference.setDate(reference.getDate() - daysBack);

    if (isWeekend(reference)) {
      info(daysBack === 1 ? '上一日食堂不供餐' : '上周同日食堂不供餐');
      return;
    }

    try {
      // 参考日期可能不在当前周，需要单独拉取
      const referenceWeekStart = formatDate(getMonday(reference));
      const referenceData =
        referenceWeekStart === this.data.weekStart ? weekData : await getWeeklyMenu(referenceWeekStart);
      const referenceDay = referenceData.days.find((day) => day.date === formatDate(reference));
      if (!referenceDay) {
        info('没有找到可参考的菜单');
        return;
      }

      // 参考日已预约的餐次
      const reservedTypes = MEAL_ORDER.filter((type) => {
        const meal = referenceDay.meals[type];
        return !!meal && meal.reserved;
      });
      if (reservedTypes.length === 0) {
        info(daysBack === 1 ? '上一日没有预约记录' : '上周同日没有预约记录');
        return;
      }

      // 映射到当前日期，只保留可预约的餐次
      const currentDay = weekData.days[this.data.activeIndex];
      const menuIds: number[] = [];
      const mealNames: string[] = [];
      reservedTypes.forEach((type) => {
        const meal = currentDay.meals[type];
        if (meal && !meal.deadlinePassed && !meal.reserved) {
          menuIds.push(meal.menuId);
          mealNames.push(MEAL_NAMES[type]);
        }
      });

      if (menuIds.length === 0) {
        info('当前日期没有可预约的餐次');
        return;
      }

      this.setData({
        showConfirm: true,
        confirmTitle: daysBack === 1 ? '同上一日' : '同上周',
        confirmDesc: `将为 ${formatDateLabel(currentDayTab.date)} 预约`,
        confirmMeals: mealNames,
        pendingMenuIds: menuIds,
      });
    } catch (err) {
      console.warn('读取历史预约失败', err);
      toastError('读取历史预约失败');
    }
  },

  /** 关闭确认弹窗 */
  onCloseConfirm() {
    this.setData({ showConfirm: false, pendingMenuIds: [] });
  },

  /** 确认批量预约 */
  async onConfirmBook() {
    const menuIds = this.data.pendingMenuIds;
    if (menuIds.length === 0 || this.data.confirmLoading) return;

    this.setData({ confirmLoading: true });
    try {
      const result = await reserveMealsBatch(menuIds);
      this.setData({ showConfirm: false, pendingMenuIds: [] });
      if (result.failed.length > 0) {
        info(`预约成功 ${result.success.length} 个，${result.failed.length} 个失败`);
      } else {
        success(`已预约 ${result.success.length} 个餐次`);
      }
      await this.loadWeek(this.data.weekStart, this.data.activeIndex);
    } catch (err) {
      console.warn('批量预约失败', err);
      toastError('批量预约失败');
    } finally {
      this.setData({ confirmLoading: false });
    }
  },
});

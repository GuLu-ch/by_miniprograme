import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/rating/index.ts —— 餐次评价与每周投票
 * Tab1：按天展示最近 7 天菜单，卡片内切换早/中/晚；未结束的餐次置灰并提示；支持半星
 * Tab2：按天、按餐次投票；只有已就餐结束的餐次可投票，未就餐的菜品置灰并提示
 */

import { getRatingsOverview, getVoteBoard, submitRating, submitVotes } from '../../../api/canteen';
import { formatDate, formatDateLabel, getMonday, MEAL_NAMES } from '../../../utils/date';
import { success } from '../../../utils/toast';
import type { DetailEvent, MealType } from '../../../types/index';

const MEAL_ORDER: MealType[] = ['breakfast', 'lunch', 'dinner'];

/* ===== 餐次评价 ===== */

interface MealCell {
  type: MealType;
  name: string;
  hasMenu: boolean;
  finished: boolean;
  rated: boolean;
  rating: number;
  reason: string;
  menuId: number;
  dishes: string[];
}

interface DayCard {
  date: string;
  dateText: string;
  isToday: boolean;
  activeIndex: number;
  meals: MealCell[];
}

/* ===== 投票 ===== */

interface VoteDishView {
  id: number;
  name: string;
  category: string | null;
  checked: boolean;
  /** 是否可投票（所属餐次已结束） */
  votable: boolean;
}

interface VoteMealView {
  type: MealType;
  name: string;
  finished: boolean;
  dishes: VoteDishView[];
}

interface VoteDay {
  date: string;
  dateText: string;
  isToday: boolean;
  meals: VoteMealView[];
  /** 当天是否有任何菜单 */
  hasAny: boolean;
  /** 当天是否有可投票的餐次 */
  hasVotable: boolean;
}

Page({
  data: {
    animOn: false,
    tab: 0,

    /** 餐次评价 */
    loadingRate: true,
    days: [] as DayCard[],
    submittingKey: '',

    /** 按周投票 */
    loadingVote: true,
    voteWeekStart: '',
    voteDays: [] as VoteDay[],
    voteHasAny: false,
    voteSavedCount: 0,
    voteSelectedCount: 0,
    voteDirty: false,
    voteSubmitting: false,
  },

  onShow() {
    restartAnim(this);
    this.loadRatings();
    this.loadVoteBoard();
  },

  onPullDownRefresh() {
    Promise.all([this.loadRatings(), this.loadVoteBoard()]).finally(() => wx.stopPullDownRefresh());
  },

  /** 切换 tab */
  onTabChange(event: DetailEvent<number>) {
    this.setData({ tab: Number(event.detail) });
  },

  /** ===== Tab1：餐次评价 ===== */

  async loadRatings() {
    this.setData({ loadingRate: true });
    try {
      const rows = await getRatingsOverview(7);
      const today = formatDate(new Date());
      const days: DayCard[] = rows.map((row) => {
        const meals: MealCell[] = MEAL_ORDER.map((type) => {
          const meal = row.meals[type] ?? null;
          return {
            type,
            name: MEAL_NAMES[type],
            hasMenu: !!meal,
            finished: meal ? meal.finished : false,
            rated: meal ? meal.rated : false,
            rating: meal && meal.rating ? meal.rating : 0,
            reason: meal && meal.reason ? meal.reason : '',
            menuId: meal ? meal.menuId : 0,
            dishes: meal ? meal.dishes : [],
          };
        });

        // 默认选中第一个「已结束且未评价」的餐次，其次第一个有菜单的餐次
        let activeIndex = meals.findIndex((meal) => meal.hasMenu && meal.finished && !meal.rated);
        if (activeIndex < 0) activeIndex = meals.findIndex((meal) => meal.hasMenu);
        if (activeIndex < 0) activeIndex = 0;

        return {
          date: row.date,
          dateText: formatDateLabel(row.date),
          isToday: row.date === today,
          activeIndex,
          meals,
        };
      });
      this.setData({ days, loadingRate: false });
    } catch (err) {
      console.warn('加载评价总览失败', err);
      this.setData({ loadingRate: false });
    }
  },

  /** 切换卡片内的餐次；不可评价时给出提示 */
  onSelectMeal(event: WechatMiniprogram.TouchEvent) {
    const { day, meal } = event.currentTarget.dataset as { day: number; meal: number };
    const card = this.data.days[day];
    if (!card) return;
    const cell = card.meals[meal];
    if (!cell) return;

    if (!cell.hasMenu) {
      wx.showToast({ title: '该餐次暂无菜单', icon: 'none' });
      return;
    }
    if (!cell.finished) {
      wx.showToast({ title: '还未就餐，暂不可评价', icon: 'none' });
      return;
    }
    this.setData({ [`days[${day}].activeIndex`]: meal });
  },

  /** 评分（支持半星） */
  onRate(event: DetailEvent<number>) {
    const { day, meal } = event.currentTarget.dataset as { day: number; meal: number };
    this.setData({ [`days[${day}].meals[${meal}].rating`]: Number(event.detail) });
  },

  /** 输入低分原因 */
  onReason(event: DetailEvent<string>) {
    const { day, meal } = event.currentTarget.dataset as { day: number; meal: number };
    this.setData({ [`days[${day}].meals[${meal}].reason`]: event.detail ?? '' });
  },

  /** 提交评价 */
  async onSubmit(event: WechatMiniprogram.TouchEvent) {
    const { day, meal } = event.currentTarget.dataset as { day: number; meal: number };
    const card = this.data.days[day];
    const cell = card ? card.meals[meal] : null;
    if (!card || !cell || !cell.rating) return;
    if (cell.rating <= 2 && !cell.reason.trim()) {
      wx.showToast({ title: '请填写低分原因', icon: 'none' });
      return;
    }

    const key = `${card.date}-${meal}`;
    this.setData({ submittingKey: key });
    try {
      await submitRating(cell.menuId, cell.rating, cell.reason.trim() || undefined);
      success('评价已提交');
      this.setData({ [`days[${day}].meals[${meal}].rated`]: true });
    } catch (err) {
      console.warn('提交评价失败', err);
    } finally {
      this.setData({ submittingKey: '' });
    }
  },

  /** ===== Tab2：按天投票 ===== */

  async loadVoteBoard() {
    this.setData({ loadingVote: true });
    try {
      const weekStart = formatDate(getMonday(new Date()));
      const board = await getVoteBoard(weekStart);
      const today = formatDate(new Date());

      const voteDays: VoteDay[] = board.map((day) => {
        const voted = new Set<number>(day.votedDishIds);
        const meals: VoteMealView[] = [];

        MEAL_ORDER.forEach((type) => {
          const meal = day.meals[type];
          if (!meal) return;
          const dishes: VoteDishView[] = meal.dishes.map((dish) => ({
            id: dish.id,
            name: dish.name,
            category: dish.category,
            // 投票以「周」为单位，同一道菜一周只计一票
            checked: meal.finished && voted.has(dish.id),
            votable: meal.finished,
          }));
          meals.push({ type, name: MEAL_NAMES[type], finished: meal.finished, dishes });
        });

        return {
          date: day.date,
          dateText: formatDateLabel(day.date),
          isToday: day.date === today,
          meals,
          hasAny: meals.length > 0,
          hasVotable: meals.some((meal) => meal.finished),
        };
      });

      const saved = this.countSelected(voteDays);
      this.setData({
        voteWeekStart: weekStart,
        voteDays,
        voteHasAny: voteDays.some((day) => day.hasAny),
        voteSavedCount: saved,
        voteSelectedCount: saved,
        voteDirty: false,
        loadingVote: false,
      });
    } catch (err) {
      console.warn('加载投票面板失败', err);
      this.setData({ loadingVote: false });
    }
  },

  /** 汇总当前选中的菜品数量（同一菜品只计一次） */
  countSelected(days: VoteDay[]): number {
    const ids = new Set<number>();
    days.forEach((day) => {
      day.meals.forEach((meal) => {
        meal.dishes.forEach((dish) => {
          if (dish.checked && dish.votable) ids.add(dish.id);
        });
      });
    });
    return ids.size;
  },

  /** 勾选 / 取消某道菜 */
  onToggleDish(event: WechatMiniprogram.TouchEvent) {
    const { day, meal, dish } = event.currentTarget.dataset as { day: number; meal: number; dish: number };
    const dayData = this.data.voteDays[day];
    if (!dayData || this.data.voteSubmitting) return;
    const mealData = dayData.meals[meal];
    if (!mealData) return;
    const cell = mealData.dishes[dish];
    if (!cell) return;

    // 未结束的餐次不可投票
    if (!cell.votable) {
      wx.showToast({ title: '该餐次还未结束，暂不可投票', icon: 'none' });
      return;
    }

    const nextChecked = !cell.checked;
    // 同一道菜可能在多个餐次出现，勾选状态必须同步，否则无法取消
    const voteDays = this.data.voteDays.map((item) => ({
      ...item,
      meals: item.meals.map((mealItem) => ({
        ...mealItem,
        dishes: mealItem.dishes.map((dishItem) =>
          dishItem.id === cell.id ? { ...dishItem, checked: nextChecked } : dishItem
        ),
      })),
    }));
    this.setData({
      voteDays,
      voteDirty: true,
      voteSelectedCount: this.countSelected(voteDays),
    });
  },

  /** 一次性保存本周投票；同一道菜在本周只计一票 */
  async onSaveWeek() {
    if (!this.data.voteDirty || this.data.voteSubmitting) return;

    const ids = new Set<number>();
    this.data.voteDays.forEach((day) => {
      day.meals.forEach((meal) => {
        meal.dishes.forEach((dish) => {
          if (dish.checked && dish.votable) ids.add(dish.id);
        });
      });
    });
    const dishIds = Array.from(ids);

    this.setData({ voteSubmitting: true });
    try {
      await submitVotes(this.data.voteWeekStart, dishIds);
      success(dishIds.length > 0 ? `已保存本周 ${dishIds.length} 票` : '已清空本周投票');
      this.setData({
        voteSavedCount: dishIds.length,
        voteSelectedCount: dishIds.length,
        voteDirty: false,
      });
    } catch (err) {
      console.warn('保存投票失败', err);
    } finally {
      this.setData({ voteSubmitting: false });
    }
  },
});

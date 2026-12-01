import { restartAnim } from '../../../utils/animate';
/**
 * pages/profile/reservations/index.ts —— 我的就餐记录
 */

import { getMyReservations } from '../../../api/canteen';
import { formatDate, formatMonthDay, MEAL_NAMES, parseDate, weekdayCN } from '../../../utils/date';


interface RecordView {
  id: number;
  dayText: string;
  weekText: string;
  isToday: boolean;
  mealText: string;
  dishes: string[];
  status: string;
}

Page({
  data: {
    animOn: false,
    loading: true,
    list: [] as RecordView[],
    finished: false,
    page: 1,
    total: 0,
  },

  onShow() {
    restartAnim(this);
    this.reload();
  },

  onPullDownRefresh() {
    this.reload().finally(() => wx.stopPullDownRefresh());
  },

  /** 触底加载更多 */
  onReachBottom() {
    if (this.data.finished || this.data.loading) return;
    this.loadMore();
  },

  /** 重新加载第一页 */
  async reload() {
    this.setData({ page: 1, finished: false });
    await this.fetchPage(1, true);
  },

  /** 加载下一页 */
  async loadMore() {
    await this.fetchPage(this.data.page + 1, false);
  },

  /** 分页拉取 */
  async fetchPage(page: number, replace: boolean) {
    this.setData({ loading: replace });
    try {
      const result = await getMyReservations(page, 20);
      const today = formatDate(new Date());
      const rows: RecordView[] = result.list.map((item) => {

        const date = parseDate(item.date);
        return {
          id: item.id,
          dayText: formatMonthDay(date).replace('-', '/'),
          weekText: weekdayCN(date),
          isToday: item.date === today,
          mealText: MEAL_NAMES[item.mealType] ?? item.mealType,
          dishes: item.dishes,
          status: item.status,
        };
      });
      const list = replace ? rows : [...this.data.list, ...rows];
      this.setData({
        list,
        page,
        total: result.total,
        finished: list.length >= result.total,
        loading: false,
      });
    } catch (err) {
      console.warn('加载就餐记录失败', err);
      this.setData({ loading: false });
    }
  },
});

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
    loadingMore: false,
    page: 1,
    total: 0,
  },

  /** 请求序号：下拉刷新时淘汰旧请求，避免重复追加 */
  _requestSeq: 0,

  onShow() {
    restartAnim(this);
    this.reload();
  },

  onPullDownRefresh() {
    this.reload().finally(() => wx.stopPullDownRefresh());
  },

  /** 触底加载更多 */
  onReachBottom() {
    if (this.data.finished || this.data.loading || this.data.loadingMore) return;
    this.fetchPage(this.data.page + 1, false);
  },

  /** 重新加载第一页 */
  async reload() {
    this.setData({ page: 1, finished: false });
    await this.fetchPage(1, true);
  },

  /** 分页拉取，loadingMore 防止连续触底重复请求同一页 */
  async fetchPage(page: number, replace: boolean) {
    const seq = ++this._requestSeq;
    this.setData(replace ? { loading: true } : { loadingMore: true });
    try {
      const result = await getMyReservations(page, 20);
      if (seq !== this._requestSeq) return;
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
        loadingMore: false,
      });
    } catch (err) {
      if (seq === this._requestSeq) {
        console.warn('加载就餐记录失败', err);
        this.setData({ loading: false, loadingMore: false });
      }
    }
  },
});

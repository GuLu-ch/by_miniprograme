import { restartAnim } from '../../../utils/animate';
/**
 * pages/profile/votes/index.ts —— 我的投票记录
 * 按周分组，但展示为「12/01 - 12/05」的日期区间，不使用周序号。
 */

import { getMyVotes } from '../../../api/canteen';
import { formatMonthDay, parseDate } from '../../../utils/date';

interface WeekView {
  /** 本周周一日期，作为分组标识（不展示） */
  weekStart: string;
  /** 展示用日期区间，如 12/01 - 12/05 */
  rangeText: string;
  dishes: string[];
  total: number;
}

Page({
  data: {
    animOn: false,
    loading: true,
    weeks: [] as WeekView[],
  },

  onShow() {
    restartAnim(this);
    this.loadVotes();
  },

  onPullDownRefresh() {
    this.loadVotes().finally(() => wx.stopPullDownRefresh());
  },

  /** 拉取投票记录并按周分组 */
  async loadVotes() {
    this.setData({ loading: true });
    try {
      const records = await getMyVotes();

      // 每个返回项已经是完整的一周，按周展示；同一道菜只出现一次
      const weeks: WeekView[] = [...records]
        .sort((a, b) => b.weekStart.localeCompare(a.weekStart))
        .map((record) => {
          const monday = parseDate(record.weekStart);
          const friday = new Date(monday);
          friday.setDate(monday.getDate() + 4);
          return {
            weekStart: record.weekStart,
            rangeText: `${formatMonthDay(monday).replace('-', '/')} - ${formatMonthDay(friday).replace('-', '/')}`,
            dishes: record.dishes,
            total: record.dishes.length,
          };
        });

      this.setData({ weeks, loading: false });
    } catch (err) {
      console.warn('加载投票记录失败', err);
      this.setData({ loading: false });
    }
  },
});

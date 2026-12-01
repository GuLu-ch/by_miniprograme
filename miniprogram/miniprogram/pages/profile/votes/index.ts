import { restartAnim } from '../../../utils/animate';
/**
 * pages/profile/votes/index.ts —— 我的投票记录
 * 按周分组，但展示为「12/01 - 12/05」的日期区间，不使用周序号。
 */

import { getMyVotes } from '../../../api/canteen';
import { formatDate, formatMonthDay, getMonday, parseDate, weekdayCN } from '../../../utils/date';

interface WeekView {
  /** 本周周一日期，作为分组标识（不展示） */
  weekStart: string;
  /** 展示用日期区间，如 12/01 - 12/05 */
  rangeText: string;
  days: { date: string; dateText: string; weekText: string; dishes: string[] }[];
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

      // 以该周周一日期作为分组键
      const grouped = new Map<string, { date: string; dateText: string; weekText: string; dishes: string[] }[]>();
      [...records]
        .sort((a, b) => a.date.localeCompare(b.date))
        .forEach((record) => {
          const date = parseDate(record.date);
          const weekStart = formatDate(getMonday(date));
          const days = grouped.get(weekStart) ?? [];
          days.push({
            date: record.date,
            dateText: record.date.slice(5).replace('-', '/'),
            weekText: weekdayCN(date),
            dishes: record.dishes,
          });
          grouped.set(weekStart, days);
        });

      const weeks: WeekView[] = Array.from(grouped.entries())
        .sort((a, b) => b[0].localeCompare(a[0]))
        .map(([weekStart, days]) => {
          const monday = parseDate(weekStart);
          const friday = new Date(monday);
          friday.setDate(monday.getDate() + 4);
          return {
            weekStart,
            rangeText: `${formatMonthDay(monday).replace('-', '/')} - ${formatMonthDay(friday).replace('-', '/')}`,
            days,
            total: days.reduce((sum, day) => sum + day.dishes.length, 0),
          };
        });

      this.setData({ weeks, loading: false });
    } catch (err) {
      console.warn('加载投票记录失败', err);
      this.setData({ loading: false });
    }
  },
});

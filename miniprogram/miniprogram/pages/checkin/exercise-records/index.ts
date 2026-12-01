import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/exercise-records/index.ts —— 我的运动打卡记录
 */

import { getMyExerciseCheckins } from '../../../api/checkin';
import { formatMonthDay, parseDate } from '../../../utils/date';


interface RecordView {
  id: number;
  cover: string;
  extraCount: number;
  sportType: string;
  dateText: string;
  slotText: string;
  metricText: string;
  status: string;
  rejectReason: string | null;
}

Page({
  data: {
    animOn: false,
    loading: true,
    list: [] as RecordView[],
  },

  onShow() {
    restartAnim(this);
    this.loadList();
  },

  onPullDownRefresh() {
    this.loadList().finally(() => wx.stopPullDownRefresh());
  },

  async loadList() {
    this.setData({ loading: true });
    try {
      const result = await getMyExerciseCheckins(1, 50);
      const list: RecordView[] = result.list.map((item) => {

        const metrics: string[] = [];
        if (item.calories) metrics.push(`${item.calories} 千卡`);
        if (item.distanceKm) metrics.push(`${item.distanceKm} km`);
        return {
          id: item.id,
          cover: item.imageUrls[0] ?? '',
          extraCount: Math.max(0, item.imageUrls.length - 1),
          sportType: item.sportType,
          dateText: formatMonthDay(parseDate(item.checkinDate)),
          slotText: `${item.startHour}:00 - ${item.endHour}:00`,
          metricText: metrics.join(' · '),
          status: item.status,
          rejectReason: item.rejectReason,
        };
      });
      this.setData({ list, loading: false });
    } catch (err) {
      console.warn('加载打卡记录失败', err);
      this.setData({ loading: false });
    }
  },
});

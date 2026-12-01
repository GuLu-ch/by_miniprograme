import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/exercise-records/index.ts —— 我的运动打卡记录
 */

import { getMyExerciseCheckins } from '../../../api/checkin';
import { formatMonthDay, parseDate } from '../../../utils/date';


interface RecordView {
  id: number;
  imageUrls: string[];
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
    loadingMore: false,
    finished: false,
    page: 1,
    total: 0,
    list: [] as RecordView[],
  },

  /** 请求序号：下拉刷新会淘汰尚未返回的旧请求 */
  _requestSeq: 0,

  onShow() {
    restartAnim(this);
    this.reload();
  },

  onPullDownRefresh() {
    this.reload().finally(() => wx.stopPullDownRefresh());
  },

  onReachBottom() {
    if (this.data.loading || this.data.loadingMore || this.data.finished) return;
    this.fetchPage(this.data.page + 1, false);
  },

  async reload() {
    this.setData({ page: 1, finished: false });
    await this.fetchPage(1, true);
  },

  async fetchPage(page: number, replace: boolean) {
    const seq = ++this._requestSeq;
    this.setData(replace ? { loading: true } : { loadingMore: true });
    try {
      const result = await getMyExerciseCheckins(page, 20);
      if (seq !== this._requestSeq) return;
      const rows: RecordView[] = result.list.map((item) => {
        const metrics: string[] = [];
        if (item.calories) metrics.push(`${item.calories} 千卡`);
        if (item.distanceKm) metrics.push(`${item.distanceKm} km`);
        return {
          id: item.id,
          imageUrls: item.imageUrls,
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
        console.warn('加载打卡记录失败', err);
        this.setData({ loading: false, loadingMore: false });
      }
    }
  },

  /** 查看多张打卡图片 */
  onPreview(event: WechatMiniprogram.TouchEvent) {
    const { record, index } = event.currentTarget.dataset as { record: number; index: number };
    const urls = this.data.list[Number(record)]?.imageUrls ?? [];
    if (urls.length === 0) return;
    wx.previewImage({ current: urls[Number(index)] ?? urls[0], urls });
  },
});

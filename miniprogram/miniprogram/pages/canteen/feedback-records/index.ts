import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/feedback-records/index.ts —— 我的反馈记录
 */

import { getMyFeedbacks } from '../../../api/canteen';
import { formatDateTime } from '../../../utils/date';
import type { Feedback } from '../../../types/index';


interface FeedbackView extends Feedback {
  timeText: string;
}

Page({
  data: {
    animOn: false,
    loading: true,
    list: [] as FeedbackView[],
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
      const rows = await getMyFeedbacks();
      const list: FeedbackView[] = rows.map((row) => {

        return {
          ...row,
          status: row.status,
          timeText: formatDateTime(row.createdAt),
        };
      });
      this.setData({ list, loading: false });
    } catch (err) {
      console.warn('加载反馈记录失败', err);
      this.setData({ loading: false });
    }
  },
});

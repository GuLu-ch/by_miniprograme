import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/task-records/index.ts —— 我的季度任务打卡历史
 * 展示每一次提交的图片、备注、审核状态和驳回原因，而不是只保留最近一次状态。
 */

import { getMyTaskCheckins } from '../../../api/checkin';
import { formatDateLabel } from '../../../utils/date';

/** 任务类型展示 */
const TYPE_LABELS: Record<string, string> = {
  location: '地点打卡',
  sport: '运动打卡',
  art: '德艺打卡',
};

interface RecordView {
  id: number;
  taskTitle: string;
  typeLabel: string;
  dateText: string;
  remark: string;
  status: string;
  rejectReason: string | null;
  imageUrls: string[];
  cover: string;
  extraCount: number;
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
      const rows = await getMyTaskCheckins();
      const list: RecordView[] = rows.map((item) => {
        const typeLabel = TYPE_LABELS[item.taskType] ?? item.taskType;
        return {
          id: item.id,
          taskTitle: item.taskTitle,
          typeLabel,
          // createdAt 由后端以 YYYY-MM-DD HH:mm:ss 返回，取日期部分展示
          dateText: formatDateLabel(item.createdAt.slice(0, 10)),
          remark: item.remark ?? '',
          status: item.status,
          rejectReason: item.rejectReason,
          imageUrls: item.imageUrls,
          cover: item.imageUrls[0] ?? '',
          extraCount: Math.max(0, item.imageUrls.length - 1),
        };
      });
      this.setData({ list, loading: false });
    } catch (err) {
      console.warn('加载季度打卡记录失败', err);
      this.setData({ loading: false });
    }
  },

  /** 查看该次打卡的全部图片 */
  onPreview(event: WechatMiniprogram.TouchEvent) {
    const { record, index } = event.currentTarget.dataset as {
      record: number;
      index: number;
    };
    const urls = this.data.list[Number(record)]?.imageUrls ?? [];
    if (urls.length === 0) return;
    wx.previewImage({ current: urls[Number(index)] ?? urls[0], urls });
  },
});

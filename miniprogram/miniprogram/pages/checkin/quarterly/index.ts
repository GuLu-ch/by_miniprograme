import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/quarterly/index.ts —— 季度任务列表
 */

import { getQuarterlyTasks, getMyTaskCheckins } from '../../../api/checkin';
import { formatMonthDay, formatYearMonth, parseDate } from '../../../utils/date';

/** 任务类型展示 */
const TYPE_META: Record<string, { label: string; icon: string }> = {
  location: { label: '地点打卡', icon: 'location-o' },
  sport: { label: '运动打卡', icon: 'fire-o' },
  art: { label: '德艺打卡', icon: 'brush-o' },
};


interface TaskView {
  id: number;
  title: string;
  description: string;
  typeKey: string;
  typeLabel: string;
  icon: string;
  targetText: string;
  dateText: string;
  status: string;
  done: boolean;
}

Page({
  data: {
    animOn: false,
    loading: true,
    monthText: '',
    tasks: [] as TaskView[],
  },

  onShow() {
    restartAnim(this);
    this.loadTasks();
  },

  onPullDownRefresh() {
    this.loadTasks().finally(() => wx.stopPullDownRefresh());
  },

  async loadTasks() {
    this.setData({ loading: true });
    try {
      const month = formatYearMonth(new Date());
      const [tasks, checkins] = await Promise.all([getQuarterlyTasks(month), getMyTaskCheckins()]);

      // 任务 -> 最近一次打卡状态
      const statusByTask = new Map<number, string>();
      checkins.forEach((item) => {
        if (!statusByTask.has(item.taskId)) statusByTask.set(item.taskId, item.status);
      });

      const taskViews: TaskView[] = tasks.map((task) => {
        const meta = TYPE_META[task.taskType] ?? { label: task.taskType, icon: 'flag-o' };

        const status = statusByTask.get(task.id) || '';

        return {
          id: task.id,
          title: task.title,
          description: task.description ?? '',
          typeKey: task.taskType,
          typeLabel: meta.label,
          icon: meta.icon,
          targetText: task.targetValue ? `目标：${task.targetValue}` : '',
          dateText: `${formatMonthDay(parseDate(task.startDate))} - ${formatMonthDay(parseDate(task.endDate))}`,
          status,
          done: status === 'pending' || status === 'approved',
        };
      });

      this.setData({
        tasks: taskViews,
        monthText: month,
        loading: false,
      });
    } catch (err) {
      console.warn('加载季度任务失败', err);
      this.setData({ loading: false });
    }
  },

  /** 去打卡 */
  onGoCheckin(event: WechatMiniprogram.TouchEvent) {
    const { id, title, typeKey, desc } = event.currentTarget.dataset as {
      id: number;
      title: string;
      typeKey: string;
      desc: string;
    };
    const url =
      `/pages/checkin/task-checkin/index?id=${id}` +
      `&title=${encodeURIComponent(title)}` +
      `&type=${typeKey}` +
      `&desc=${encodeURIComponent(desc || '')}`;
    wx.navigateTo({ url });
  },

  /** 查看完整的季度打卡历史 */
  onRecords() {
    wx.navigateTo({ url: '/pages/checkin/task-records/index' });
  },
});

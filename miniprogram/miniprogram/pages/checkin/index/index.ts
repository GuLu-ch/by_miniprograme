import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/index/index.ts —— 打卡首页
 * 汇总本周运动、本月任务与证书数量，并提供三个入口。
 */

import { getExerciseTasks, getQuarterlyTasks, getMyCertificates } from '../../../api/checkin';
import { formatDate, formatYearMonth, getMonday } from '../../../utils/date';

interface Entry {
  key: string;
  icon: string;
  title: string;
  desc: string;
  url: string;
  /** 进度百分比（0–100），有值时展示进度条 */
  progress?: number;
  progressText?: string;
}

Page({
  data: {
    animOn: false,
    loading: true,
    weekCount: 0,
    taskCount: 0,
    certCount: 0,
    entries: [] as Entry[],
  },

  onShow() {
    restartAnim(this);
    this.loadSummary();
  },

  onPullDownRefresh() {
    this.loadSummary().finally(() => wx.stopPullDownRefresh());
  },

  async loadSummary() {
    this.setData({ loading: true });
    const weekStart = formatDate(getMonday(new Date()));
    const month = formatYearMonth(new Date());

    try {
      const [tasks, quarterlies, certificates] = await Promise.all([
        getExerciseTasks(weekStart).catch(() => []),
        getQuarterlyTasks(month).catch(() => []),
        getMyCertificates().catch(() => []),
      ]);

      // 直接使用后端按任务统计的审核通过次数，避免把待审/驳回算作完成
      const currentTask = tasks.length > 0 ? tasks[0] : null;
      const weekCount = currentTask?.approvedCount ?? 0;
      const pendingCount = currentTask?.pendingCount ?? 0;
      const target = currentTask?.targetValue ?? null;
      const entries: Entry[] = [
        {
          key: 'exercise',
          icon: 'fire-o',
          title: '运动打卡',
          desc: target
            ? `已通过 ${weekCount} 次 · 目标 ${target} 次${pendingCount ? ` · 待审 ${pendingCount} 次` : ''}`
            : `已通过 ${weekCount} 次${pendingCount ? ` · 待审 ${pendingCount} 次` : ''}`,
          url: '/pages/checkin/exercise/index',
          progress: target ? Math.min(100, Math.round((weekCount / target) * 100)) : 0,
          progressText: target ? `${weekCount}/${target}` : `${weekCount}`,
        },
        {
          key: 'quarterly',
          icon: 'flag-o',
          title: '季度任务',
          desc: `本月 ${quarterlies.length} 个任务`,
          url: '/pages/checkin/quarterly/index',
        },
        {
          key: 'certificate',
          icon: 'certificate',
          title: '从业证书',
          desc: `已上传 ${certificates.length} 本`,
          url: '/pages/checkin/certificate/index',
        },
      ];

      this.setData({
        weekCount,
        taskCount: quarterlies.length,
        certCount: certificates.length,
        entries,
        loading: false,
      });
    } catch (err) {
      console.warn('加载打卡汇总失败', err);
      this.setData({ loading: false });
    }
  },

  onEntry(event: WechatMiniprogram.TouchEvent) {
    wx.navigateTo({ url: event.currentTarget.dataset.url as string });
  },
});

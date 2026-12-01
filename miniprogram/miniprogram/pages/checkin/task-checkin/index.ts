import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/task-checkin/index.ts —— 季度任务打卡提交
 */

import { submitTaskCheckin } from '../../../api/checkin';
import { success } from '../../../utils/toast';
import type { DetailEvent } from '../../../types/index';

/** 任务类型展示 */
const TYPE_LABELS: Record<string, string> = {
  location: '地点打卡',
  sport: '运动打卡',
  art: '德艺打卡',
};


Page({
  onShow() {
    restartAnim(this);
  },

  data: {
    animOn: false,
    taskId: 0,
    title: '',
    desc: '',
    typeLabel: '',
    imageUrls: [] as string[],
    uploading: false,
    remark: '',
    textareaAutosize: { minHeight: 120 },
    submitting: false,
  },


  onLoad(options: Record<string, string | undefined>) {
    this.setData({
      taskId: Number(options.id ?? 0),
      title: options.title ? decodeURIComponent(options.title) : '',
      desc: options.desc ? decodeURIComponent(options.desc) : '',
      typeLabel: TYPE_LABELS[options.type ?? ''] ?? '任务打卡',
    });
  },

  /** 图片上传状态变化（由 image-uploader 组件回调） */
  onImagesChange(event: DetailEvent<{ urls: string[]; uploading: boolean }>) {
    this.setData({
      imageUrls: event.detail.urls,
      uploading: event.detail.uploading,
    });
  },

  onRemarkChange(event: DetailEvent<string>) {
    this.setData({ remark: event.detail ?? '' });
  },

  /** 提交 */
  async onSubmit() {
    const { taskId, imageUrls, remark, uploading, submitting } = this.data;
    if (submitting || uploading) return;
    if (imageUrls.length === 0) {
      wx.showToast({ title: '请上传打卡图片', icon: 'none' });
      return;
    }

    this.setData({ submitting: true });
    try {
      await submitTaskCheckin(taskId, imageUrls, remark.trim() || undefined);
      success('打卡已提交，等待审核');
      setTimeout(() => wx.navigateBack(), 800);
    } catch (err) {
      console.warn('提交任务打卡失败', err);
    } finally {
      this.setData({ submitting: false });
    }
  },
});
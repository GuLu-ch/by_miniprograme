import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/feedback/index.ts —— 食堂意见反馈
 * 匿名提交，页面不做任何身份展示。
 */

import { submitFeedback } from '../../../api/canteen';
import { success } from '../../../utils/toast';
import { countText } from '../../../utils/validate';
import type { DetailEvent } from '../../../types/index';

Page({
  onShow() {
    restartAnim(this);
  },

  data: {
    animOn: false,
    content: '',
    canSubmit: false,
    submitting: false,
    /** 文本域高度：minHeight 单位为 px，200px 约 10 行 */
    textareaAutosize: { minHeight: 200 },
  },

  /** 输入变化 */
  onInput(event: DetailEvent<string>) {
    const content = event.detail ?? '';
    this.setData({ content, canSubmit: countText(content) > 0 });
  },

  /** 提交反馈 */
  async onSubmit() {
    const { content, canSubmit, submitting } = this.data;
    if (!canSubmit || submitting) return;

    this.setData({ submitting: true });
    try {
      await submitFeedback(content.trim());
      success('反馈已提交');
      this.setData({ content: '', canSubmit: false });
    } catch (err) {
      console.warn('提交反馈失败', err);
    } finally {
      this.setData({ submitting: false });
    }
  },

  /** 查看历史反馈 */
  onRecords() {
    wx.navigateTo({ url: '/pages/canteen/feedback-records/index' });
  },
});

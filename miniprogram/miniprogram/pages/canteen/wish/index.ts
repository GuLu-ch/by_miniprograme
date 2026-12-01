import { restartAnim } from '../../../utils/animate';
/**
 * pages/canteen/wish/index.ts —— 心愿菜单提交
 */

import { submitWish } from '../../../api/canteen';
import { success } from '../../../utils/toast';
import { countText } from '../../../utils/validate';
import type { DetailEvent } from '../../../types/index';

Page({
  onShow() {
    restartAnim(this);
  },

  data: {
    animOn: false,
    dishName: '',
    reason: '',
    canSubmit: false,
    submitting: false,
    /** 文本域高度：minHeight 单位为 px，200px 约 10 行 */
    textareaAutosize: { minHeight: 200 },
  },

  /** 菜名输入 */
  onDishNameChange(event: DetailEvent<string>) {
    const dishName = event.detail ?? '';
    this.setData({ dishName, canSubmit: countText(dishName) > 0 });
  },

  /** 理由输入 */
  onReasonChange(event: DetailEvent<string>) {
    this.setData({ reason: event.detail ?? '' });
  },

  /** 提交心愿 */
  async onSubmit() {
    const { dishName, reason, canSubmit, submitting } = this.data;
    if (!canSubmit || submitting) return;

    this.setData({ submitting: true });
    try {
      await submitWish(dishName.trim(), reason.trim() || undefined);
      success('心愿已提交');
      this.setData({ dishName: '', reason: '', canSubmit: false });
    } catch (err) {
      console.warn('提交心愿失败', err);
    } finally {
      this.setData({ submitting: false });
    }
  },

  /** 查看心愿记录 */
  onRecords() {
    wx.navigateTo({ url: '/pages/canteen/wish-records/index' });
  },
});

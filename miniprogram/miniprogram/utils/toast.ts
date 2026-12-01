/**
 * toast.ts —— 轻提示封装
 * 统一封装 wx.showToast / wx.showLoading / wx.showModal，页面中不直接调用原生 API（AGENTS.md 2.2）。
 */

/** 成功提示 */
export const success = (message: string): void => {
  wx.showToast({ title: message, icon: 'success', duration: 2000 });
};

/** 失败提示 */
export const error = (message: string): void => {
  wx.showToast({ title: message, icon: 'error', duration: 2500 });
};

/** 纯文本提示（内容较长时使用） */
export const info = (message: string): void => {
  wx.showToast({ title: message, icon: 'none', duration: 2500 });
};

/** 显示加载中 */
export const showLoading = (message = '加载中'): void => {
  wx.showLoading({ title: message, mask: true });
};

/** 隐藏加载中 */
export const hideLoading = (): void => {
  wx.hideLoading();
};

/** 确认弹窗，返回 Promise<boolean>，true 表示用户点击了确定 */
export const confirm = (message: string, title = '提示'): Promise<boolean> => {
  return new Promise((resolve) => {
    wx.showModal({
      title,
      content: message,
      success: (res) => resolve(res.confirm),
      fail: () => resolve(false),
    });
  });
};

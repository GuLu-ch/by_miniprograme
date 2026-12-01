/**
 * components/status-tag —— 业务状态标签
 * 统一各页面的「状态 → 文案 + 颜色」映射，避免每页重复定义。
 * 用法：<status-tag mode="review" status="{{item.status}}" />
 */

/** 各业务域的状态映射：status -> [文案, van-tag 类型] */
const STATUS_MAPS: Record<string, Record<string, [string, string]>> = {
  /** 审核类：打卡、证书、任务 */
  review: {
    pending: ['待审核', 'warning'],
    approved: ['已通过', 'success'],
    rejected: ['已驳回', 'danger'],
  },
  /** 意见反馈 */
  feedback: {
    pending: ['待查看', 'warning'],
    read: ['已查看', 'primary'],
    resolved: ['已处理', 'success'],
  },
  /** 心愿菜单 */
  wish: {
    pending: ['待查看', 'warning'],
    read: ['已查看', 'primary'],
    adopted: ['已采纳', 'success'],
    rejected: ['未采纳', 'default'],
  },
  /** 就餐预约 */
  reservation: {
    booked: ['已预约', 'primary'],
    cancelled: ['已取消', 'default'],
  },
  /** 请假 */
  leave: {
    pending: ['待审核', 'warning'],
    approved: ['已通过', 'success'],
    rejected: ['已驳回', 'danger'],
  },
};

Component({
  properties: {
    /** 业务域：review / feedback / wish / reservation / leave */
    mode: {
      type: String,
      value: 'review',
    },
    /** 状态值 */
    status: {
      type: String,
      value: '',
    },
  },

  data: {
    text: '',
    type: 'default',
    visible: false,
  },

  observers: {
    'mode, status'(mode: string, status: string) {
      const map = STATUS_MAPS[mode] || STATUS_MAPS.review;
      const item = status ? map[status] : undefined;
      this.setData({
        text: item ? item[0] : status,
        type: item ? item[1] : 'default',
        visible: !!status,
      });
    },
  },
});

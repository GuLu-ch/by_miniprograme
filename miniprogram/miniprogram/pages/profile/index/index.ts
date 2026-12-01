import { restartAnim } from '../../../utils/animate';
/**
 * pages/profile/index/index.ts —— 我的（个人主页）
 * 展示账号信息与口味偏好摘要，提供记录入口与退出登录。
 * 头像：优先使用微信头像（登录/完善信息时上传的 avatarUrl）。
 */

import { getMyTaste } from '../../../api/canteen';
import { updateProfile } from '../../../api/user';
import { upload } from '../../../utils/request';
import { logout, getUser, setUser } from '../../../utils/auth';
import { ensureSettings, clearSettingsCache } from '../../../utils/settings';
import { confirm as showConfirm, success, error as toastError } from '../../../utils/toast';
import { LOGIN_PAGE } from '../../../config/index';

/** 角色展示 */
const ROLE_LABELS: Record<string, string> = {
  admin: '管理员',
  staff: '员工',
  chef: '厨师',
};

/** 记录入口（两列宫格） */
const RECORD_ENTRIES = [
  { key: 'reservation', icon: 'notes-o', title: '就餐记录', url: '/pages/profile/reservations/index' },
  { key: 'vote', icon: 'good-job-o', title: '投票记录', url: '/pages/profile/votes/index' },
  { key: 'exercise', icon: 'fire-o', title: '运动打卡', url: '/pages/checkin/exercise-records/index' },
  { key: 'quarterly', icon: 'flag-o', title: '季度任务', url: '/pages/checkin/quarterly/index' },
  { key: 'certificate', icon: 'medal-o', title: '从业证书', url: '/pages/checkin/certificate/index' },
  { key: 'feedback', icon: 'comment-o', title: '我的反馈', url: '/pages/canteen/feedback-records/index' },
  { key: 'wish', icon: 'gift-o', title: '我的心愿', url: '/pages/canteen/wish-records/index' },
];

Page({
  data: {
    animOn: false,
    /** 用户信息（camelCase） */
    name: '',
    phone: '',
    roleLabel: '',
    departmentText: '',
    avatarUrl: '',
    /** 头像上传中 */
    avatarUploading: false,
    /** 口味偏好 */
    tasteCount: 0,
    tabooCount: 0,
    tasteText: '',
    entries: RECORD_ENTRIES,
  },

  onShow() {
    restartAnim(this);
    this.loadProfile();
  },

  /** 加载用户信息与口味偏好 */
  async loadProfile() {
    await ensureSettings();
    const user = getUser();
    if (!user) return;

    this.setData({
      name: user.name,
      phone: user.phone.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2'),
      roleLabel: ROLE_LABELS[user.role] ?? user.role,
      departmentText: user.departments.map((item) => item.name).join(' / ') || '未分配部门',
      avatarUrl: user.avatarUrl || '',
    });

    try {
      const taste = await getMyTaste();
      this.setData({
        tasteCount: taste.preference.length,
        tabooCount: taste.taboo.length,
        tasteText: [...taste.preference, ...taste.taboo].slice(0, 3).join('、'),
      });
    } catch (err) {
      console.warn('加载口味偏好失败', err);
    }
  },

  /** 点击头像：选择微信头像后立即上传并保存 */
  onChooseAvatar(event: WechatMiniprogram.CustomEvent) {
    const path = (event.detail as { avatarUrl?: string })?.avatarUrl;
    if (!path || this.data.avatarUploading) {
      if (!path) toastError('未获取到头像，请重试');
      return;
    }
    this.saveAvatar(path);
  },

  /** 上传头像并保存到资料 */
  async saveAvatar(path: string) {
    const user = getUser();
    if (!user) return;

    // 先显示本地预览
    this.setData({ avatarUrl: path, avatarUploading: true });
    try {
      const result = await upload<{ url: string }>(path);
      await updateProfile(user.gender === 'male' ? 'male' : 'female', result.url);
      setUser({ ...user, avatarUrl: result.url });
      this.setData({ avatarUrl: result.url });
      success('头像已更新');
    } catch (err) {
      console.warn('上传头像失败', err);
      this.setData({ avatarUrl: user.avatarUrl || '' });
      toastError('头像上传失败，请重试');
    } finally {
      this.setData({ avatarUploading: false });
    }
  },

  /** 口味设置 */
  onTaste() {
    wx.navigateTo({ url: '/pages/profile/taste/index' });
  },

  /** 记录入口 */
  onEntry(event: WechatMiniprogram.TouchEvent) {
    wx.navigateTo({ url: event.currentTarget.dataset.url as string });
  },

  /** 退出登录 */
  async onLogout() {
    const confirmed = await showConfirm('确定退出登录吗？');
    if (!confirmed) return;

    logout();
    clearSettingsCache();
    wx.reLaunch({ url: LOGIN_PAGE });
  },
});

import { restartAnim } from '../../../utils/animate';
/**
 * pages/profile/bind-info/index.ts —— 首次登录完善信息
 * 必填性别（女性员工可每月申请一周运动请假）。
 * 头像：按官方「头像昵称填写」能力，通过 open-type=chooseAvatar 的 button 由用户点击确认获取。
 */

import { updateProfile } from '../../../api/user';
import { upload } from '../../../utils/request';
import { getUser, setUser, isLoggedIn } from '../../../utils/auth';
import { HOME_PAGE, LOGIN_PAGE } from '../../../config/index';
import { success, error as toastError } from '../../../utils/toast';
import type { Gender, DetailEvent } from '../../../types/index';

Page({
  onShow() {
    restartAnim(this);
  },

  data: {
    animOn: false,
    /** 性别：male / female，必填 */
    gender: '' as Gender | '',
    /** 头像地址：微信头像临时路径或已上传的远程地址 */
    avatarUrl: '',
    /** 头像是否上传中 */
    uploading: false,
    /** 是否正在提交 */
    loading: false,
  },

  onLoad() {
    // 未登录不允许进入本页
    if (!isLoggedIn()) {
      wx.reLaunch({ url: LOGIN_PAGE });
    }
  },

  /** 选择性别 */
  onGenderChange(event: DetailEvent<Gender>) {
    this.setData({ gender: event.detail });
  },

  /**
   * 获取微信头像（官方回调）
   * 官方文档：button open-type=chooseAvatar，bind:chooseavatar 回调拿到临时路径
   */
  onChooseAvatar(event: DetailEvent<{ avatarUrl: string }>) {
    const path = event.detail?.avatarUrl;
    if (!path) {
      toastError('未获取到头像，请重试');
      return;
    }
    this.saveAvatar(path);
  },

  /** 手动从相册选择头像 */
  onPickFromAlbum() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['image'],
      sourceType: ['album'],
      success: (result) => {
        const path = result.tempFiles[0]?.tempFilePath;
        if (path) {
          this.saveAvatar(path);
        }
      },
      fail: () => {
        // 用户取消选择，忽略
      },
    });
  },

  /** 上传头像并更新本地预览 */
  async saveAvatar(path: string) {
    if (this.data.uploading) return;

    // 先显示本地预览
    this.setData({ avatarUrl: path, uploading: true });
    try {
      const result = await upload<{ url: string }>(path);
      this.setData({ avatarUrl: result.url });
      success('头像已上传');
    } catch (err) {
      console.warn('上传头像失败', err);
      toastError('头像上传失败，请重试');
    } finally {
      this.setData({ uploading: false });
    }
  },

  /** 提交完善信息 */
  async onSubmit() {
    const { gender, avatarUrl, loading, uploading } = this.data;
    if (loading || uploading) return;
    if (!gender) {
      wx.showToast({ title: '请选择性别', icon: 'none' });
      return;
    }

    this.setData({ loading: true });
    try {
      // 非远程地址（本地临时路径）先上传
      let finalAvatarUrl = '';
      if (avatarUrl) {
        finalAvatarUrl = avatarUrl.startsWith('http') ? avatarUrl : (await upload<{ url: string }>(avatarUrl)).url;
      }

      await updateProfile(gender, finalAvatarUrl || undefined);

      // 同步本地缓存的用户信息
      const user = getUser();
      if (user) {
        setUser({ ...user, gender, avatarUrl: finalAvatarUrl });
      }

      success('欢迎加入');
      setTimeout(() => wx.switchTab({ url: HOME_PAGE }), 600);
    } catch (err) {
      console.warn('保存个人信息失败', err);
    } finally {
      this.setData({ loading: false });
    }
  },
});

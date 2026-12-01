import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/certificate/index.ts —— 从业证书上传
 */

import { getMyCertificates, submitCertificate, type CertificateRecord } from '../../../api/checkin';
import { success } from '../../../utils/toast';
import { formatDate } from '../../../utils/date';
import type { DetailEvent } from '../../../types/index';

interface CertificateView {
  id: number;
  name: string;
  imageUrls: string[];
  cover: string;
  extraCount: number;
  metaText: string;
  status: string;
  rejectReason: string | null;
}

Page({
  data: {
    animOn: false,
    /** 表单 */
    name: '',
    issuer: '',
    issuedDate: '',
    issuedDateText: '',
    showDate: false,
    dateValue: Date.now(),
    minDate: new Date(2000, 0, 1).getTime(),
    maxDate: Date.now(),

    /** 图片 */
    imageUrls: [] as string[],
    uploading: false,
    submitting: false,

    /** 我的证书 */
    loadingList: true,
    list: [] as CertificateView[],
  },

  onShow() {
    restartAnim(this);
    this.loadList();
  },

  onPullDownRefresh() {
    this.loadList().finally(() => wx.stopPullDownRefresh());
  },

  onNameChange(event: DetailEvent<string>) {
    this.setData({ name: event.detail ?? '' });
  },

  onIssuerChange(event: DetailEvent<string>) {
    this.setData({ issuer: event.detail ?? '' });
  },

  openDate() {
    this.setData({ showDate: true });
  },

  closeDate() {
    this.setData({ showDate: false });
  },

  onDateConfirm(event: DetailEvent<number>) {
    const date = new Date(event.detail);
    this.setData({
      issuedDate: formatDate(date),
      issuedDateText: formatDate(date),
      dateValue: event.detail,
      showDate: false,
    });
  },

  /** 图片上传状态变化（由 image-uploader 组件回调） */
  onImagesChange(event: DetailEvent<{ urls: string[]; uploading: boolean }>) {
    this.setData({
      imageUrls: event.detail.urls,
      uploading: event.detail.uploading,
    });
  },

  /** 提交证书 */
  async onSubmit() {
    const { name, issuer, issuedDate, imageUrls, uploading, submitting } = this.data;
    if (submitting || uploading) return;
    if (!name.trim()) {
      wx.showToast({ title: '请填写证书名称', icon: 'none' });
      return;
    }
    if (imageUrls.length === 0) {
      wx.showToast({ title: '请上传证书图片', icon: 'none' });
      return;
    }

    this.setData({ submitting: true });
    try {
      await submitCertificate({
        certificateName: name.trim(),
        imageUrls,
        issuedDate: issuedDate || undefined,
        issuer: issuer.trim() || undefined,
      });
      success('证书已提交，等待审核');
      this.setData({ name: '', issuer: '', issuedDate: '', issuedDateText: '', imageUrls: [] });
      await this.loadList();
    } catch (err) {
      console.warn('提交证书失败', err);
    } finally {
      this.setData({ submitting: false });
    }
  },

  /** 加载我的证书 */
  async loadList() {
    this.setData({ loadingList: true });
    try {
      const rows: CertificateRecord[] = await getMyCertificates();
      const list: CertificateView[] = rows.map((item) => ({
        id: item.id,
        name: item.certificateName,
        imageUrls: item.imageUrls,
        cover: item.imageUrls[0] ?? '',
        extraCount: Math.max(0, item.imageUrls.length - 1),
        metaText: [item.issuer, item.issuedDate].filter(Boolean).join(' · '),
        status: item.status,
        rejectReason: item.rejectReason,
      }));
      this.setData({ list, loadingList: false });
    } catch (err) {
      console.warn('加载证书失败', err);
      this.setData({ loadingList: false });
    }
  },

  /** 查看证书全部图片 */
  onPreview(event: WechatMiniprogram.TouchEvent) {
    const { record, index } = event.currentTarget.dataset as { record: number; index: number };
    const urls = this.data.list[Number(record)]?.imageUrls ?? [];
    if (urls.length === 0) return;
    wx.previewImage({ current: urls[Number(index)] ?? urls[0], urls });
  },
});

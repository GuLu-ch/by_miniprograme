/**
 * components/image-uploader —— 多图上传组件
 * 封装 van-uploader + 上传逻辑，对外只暴露 value(string[]) 与 change 事件。
 * 用法：<image-uploader value="{{urls}}" max="{{9}}" bind:change="onImagesChange" />
 */

import { upload } from '../../utils/request';
import type { DetailEvent } from '../../types/index';

interface UploadFile {
  url?: string;
  path?: string;
}

/** 内部文件项：uploaded 标记用于区分本地预览与已上传的远程图 */
interface FileItem {
  url: string;
  isImage: boolean;
  uploaded: boolean;
}

Component({
  properties: {
    /** 已上传的图片 URL 列表 */
    value: {
      type: Array,
      value: [] as string[],
    },
    /** 最大张数 */
    max: {
      type: Number,
      value: 9,
    },
    /** 是否禁用 */
    disabled: {
      type: Boolean,
      value: false,
    },
    /** 底部提示文案 */
    hint: {
      type: String,
      value: '',
    },
  },

  data: {
    fileList: [] as FileItem[],
    uploading: false,
  },

  observers: {
    value(val: string[]) {
      // 上传过程中不要用外部值覆盖本地预览
      if (this.data.fileList.some((item) => !item.uploaded)) return;

      const urls = val || [];
      const current = this.uploadedUrls();
      if (urls.length !== current.length || urls.some((url, index) => url !== current[index])) {
        this.setData({ fileList: urls.map((url) => ({ url, isImage: true, uploaded: true })) });
      }
    },
  },

  lifetimes: {
    attached() {
      const urls = (this.data.value as string[]) || [];
      this.setData({
        fileList: urls.map((url) => ({ url, isImage: true, uploaded: true })),
      });
    },
  },

  methods: {
    /** 选择图片后逐张上传（multiple 模式下 file 是数组） */
    async onAfterRead(event: DetailEvent<{ file: UploadFile | UploadFile[] }>) {
      const raw = event.detail.file;
      const files = Array.isArray(raw) ? raw : [raw];
      for (const file of files) {
        await this.uploadOne(file);
      }
    },

    /** 上传单张 */
    async uploadOne(file: UploadFile) {
      const path = file.path || file.url || '';
      if (!path) return;

      const max = Number(this.data.max) || 9;
      if (this.data.fileList.length >= max) {
        wx.showToast({ title: `最多上传 ${max} 张`, icon: 'none' });
        return;
      }

      // 先插入本地预览（未上传）
      this.setData({
        fileList: [...this.data.fileList, { url: path, isImage: true, uploaded: false }],
        uploading: true,
      });

      try {
        const result = await upload<{ url: string }>(path);
        // 用远程地址替换对应预览项
        const fileList = this.data.fileList.map((item) =>
          item.url === path ? { url: result.url, isImage: true, uploaded: true } : item
        );
        this.setData({ fileList });
      } catch (err) {
        console.warn('图片上传失败', err);
        this.setData({ fileList: this.data.fileList.filter((item) => item.url !== path) });
      } finally {
        this.syncUploading();
      }
    },

    /** 删除图片 */
    onDelete(event: DetailEvent<{ index: number }>) {
      const index = Number(event.detail.index);
      const fileList = [...this.data.fileList];
      fileList.splice(index, 1);
      this.setData({ fileList });
      this.syncUploading();
    },

    /** 已上传的远程地址 */
    uploadedUrls(): string[] {
      return this.data.fileList.filter((item) => item.uploaded).map((item) => item.url);
    },

    /** 同步上传状态并通知父组件 */
    syncUploading() {
      const uploading = this.data.fileList.some((item) => !item.uploaded);
      this.setData({ uploading });
      this.triggerEvent('change', {
        urls: this.uploadedUrls(),
        uploading,
      });
    },
  },
});

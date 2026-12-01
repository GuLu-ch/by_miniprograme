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
    /**
     * 选择图片后批量上传。
     * 先把本批全部本地预览加入列表并立即通知父页面 uploading=true，
     * 避免已有图片时父页面在补传期间误判为可提交。
     */
    async onAfterRead(event: DetailEvent<{ file: UploadFile | UploadFile[] }>) {
      const raw = event.detail.file;
      const files = Array.isArray(raw) ? raw : [raw];
      const max = Number(this.data.max) || 9;
      const available = max - this.data.fileList.length;
      if (available <= 0) {
        wx.showToast({ title: `最多上传 ${max} 张`, icon: 'none' });
        return;
      }

      const paths = files
        .map((file) => file.path || file.url || '')
        .filter((path) => !!path)
        .slice(0, available);
      if (paths.length === 0) return;

      this.setData({
        fileList: [
          ...this.data.fileList,
          ...paths.map((path) => ({ url: path, isImage: true, uploaded: false })),
        ],
        uploading: true,
      });
      // 关键：开始上传时立即同步父页面，防止竞态提交漏图
      this.triggerEvent('change', {
        urls: this.uploadedUrls(),
        uploading: true,
      });

      for (const path of paths) {
        await this.uploadItem(path);
      }
      this.syncUploading();
    },

    /** 上传单张本地图片，失败时移除对应预览 */
    async uploadItem(path: string) {
      try {
        const result = await upload<{ url: string }>(path);
        const fileList = this.data.fileList.map((item) =>
          item.url === path ? { url: result.url, isImage: true, uploaded: true } : item
        );
        this.setData({ fileList });
      } catch (err) {
        console.warn('图片上传失败', err);
        this.setData({ fileList: this.data.fileList.filter((item) => item.url !== path) });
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

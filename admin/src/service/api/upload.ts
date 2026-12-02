import { post } from '../request';

/** 上传结果 */
export interface UploadResult {
  url: string;
}

/**
 * 上传图片。
 * 文件由浏览器自动设置 multipart boundary，请求层不能强制 JSON 头。
 */
export const uploadImage = (file: File): Promise<UploadResult> => {
  const formData = new FormData();
  formData.append('file', file);
  return post<UploadResult>('/uploads', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

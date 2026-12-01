/**
 * request.ts —— 请求封装
 * 统一封装 wx.request：拼接 baseURL、携带 token、解包统一响应 { code, message, data }。
 * - code === 0：返回 data
 * - code === 1001（未登录）：清除登录态并跳转登录页
 * - 其他错误：抛出 ApiError，由调用方处理
 */

import { BASE_URL, REQUEST_TIMEOUT, LOGIN_PAGE } from '../config/index';
import { getToken, removeToken, removeUser } from './auth';
import { error as toastError } from './toast';

/** 后端统一响应结构 */
export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

/** 业务错误：携带后端 code 与 message */
export class ApiError extends Error {
  code: number;

  constructor(code: number, message: string) {
    super(message);
    this.code = code;
    this.name = 'ApiError';
  }
}

/** 请求方法 */
export type Method = 'GET' | 'POST' | 'PUT' | 'DELETE';

/** 请求配置 */
export interface RequestOptions {
  /** 查询参数，自动拼接到 URL */
  query?: Record<string, string | number | boolean | undefined>;
  /** 是否静默：为 true 时请求失败不弹错误提示，交给调用方处理 */
  silent?: boolean;
}

/** 未登录时跳转登录页（防抖，避免并发 401 多次跳转） */
let isRedirecting = false;
const redirectToLogin = (): void => {
  if (isRedirecting) return;
  isRedirecting = true;
  removeToken();
  removeUser();
  wx.reLaunch({
    url: LOGIN_PAGE,
    complete: () => {
      isRedirecting = false;
    },
  });
};

/** 拼接查询参数，忽略 undefined */
const buildQuery = (query?: RequestOptions['query']): string => {
  if (!query) return '';
  const parts = Object.keys(query)
    .filter((key) => query[key] !== undefined)
    .map((key) => `${encodeURIComponent(key)}=${encodeURIComponent(String(query[key]))}`);
  return parts.length > 0 ? `?${parts.join('&')}` : '';
};

/** 通用请求 */
const request = <T>(method: Method, url: string, data?: unknown, options: RequestOptions = {}): Promise<T> => {
  return new Promise((resolve, reject) => {
    const token = getToken();
    wx.request({
      url: `${BASE_URL}${url}${buildQuery(options.query)}`,
      method,
      data: data as WechatMiniprogram.RequestOption['data'],
      timeout: REQUEST_TIMEOUT,
      header: {
        'Content-Type': 'application/json',
        Authorization: token ? `Bearer ${token}` : '',
      },
      success: (res) => {
        const status = res.statusCode;
        const body = res.data as ApiResponse<T>;
        // 未登录 / token 失效
        if (status === 401 || body?.code === 1001) {
          redirectToLogin();
          reject(new ApiError(1001, '登录已失效，请重新登录'));
          return;
        }
        // 业务错误
        if (body?.code !== 0) {
          const err = new ApiError(body?.code ?? -1, body?.message ?? '请求失败');
          if (!options.silent) toastError(err.message);
          reject(err);
          return;
        }
        resolve(body.data);
      },
      fail: (err) => {
        if (!options.silent) toastError('网络异常，请稍后重试');
        reject(new ApiError(-1, err.errMsg));
      },
    });
  });
};

/** GET 请求 */
export const get = <T>(url: string, options?: RequestOptions): Promise<T> => request<T>('GET', url, undefined, options);

/** POST 请求 */
export const post = <T>(url: string, data?: unknown, options?: RequestOptions): Promise<T> => request<T>('POST', url, data, options);

/** PUT 请求 */
export const put = <T>(url: string, data?: unknown, options?: RequestOptions): Promise<T> => request<T>('PUT', url, data, options);

/** DELETE 请求 */
export const del = <T>(url: string, options?: RequestOptions): Promise<T> => request<T>('DELETE', url, undefined, options);

/** 上传文件（图片） */
/** 上传文件（图片）；401 时与普通请求一致跳转登录页 */
export const upload = <T>(filePath: string): Promise<T> => {
  return new Promise((resolve, reject) => {
    wx.uploadFile({
      url: `${BASE_URL}/uploads`,
      filePath,
      name: 'file',
      header: { Authorization: `Bearer ${getToken()}` },
      success: (res) => {
        // 登录失效：清除本地登录态并跳转登录页
        if (res.statusCode === 401) {
          redirectToLogin();
          reject(new ApiError(1001, '登录已失效，请重新登录'));
          return;
        }

        let body: ApiResponse<T>;
        try {
          body = JSON.parse(res.data) as ApiResponse<T>;
        } catch {
          toastError('上传失败，请重试');
          reject(new ApiError(-1, 'invalid response'));
          return;
        }

        if (body.code !== 0) {
          toastError(body.message);
          reject(new ApiError(body.code, body.message));
          return;
        }
        resolve(body.data);
      },
      fail: (err) => {
        toastError('上传失败');
        reject(new ApiError(-1, err.errMsg));
      },
    });
  });
};

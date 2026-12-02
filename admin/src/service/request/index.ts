import axios from 'axios';
import type { AxiosError, AxiosRequestConfig } from 'axios';
import { getToken } from '@/utils/storage';

/** 后端统一响应结构 */
export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

/** 业务异常：保留后端业务码，页面可据此做特殊处理。 */
export class ApiError extends Error {
  readonly code: number;
  readonly status?: number;

  constructor(code: number, message: string, status?: number) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
  }
}

/** 请求扩展配置 */
export interface AppRequestConfig extends AxiosRequestConfig {
  /** 是否由请求层自动弹出错误提示，默认 true */
  showError?: boolean;
}

type UnauthorizedHandler = () => void;

let unauthorizedHandler: UnauthorizedHandler | null = null;
let isHandlingUnauthorized = false;

const recentMessages = new Set<string>();

/** 注册登录失效处理函数，由 main.ts 在 Pinia/Router 初始化后注入。 */
export const setUnauthorizedHandler = (handler: UnauthorizedHandler): void => {
  unauthorizedHandler = handler;
};

/** 登录成功后重置失效状态，允许后续会话再次触发。 */
export const resetUnauthorizedState = (): void => {
  isHandlingUnauthorized = false;
};

/** 同一提示短时间内只展示一次，避免并发请求重复弹窗。 */
const showError = (message: string): void => {
  if (!message || recentMessages.has(message)) return;

  recentMessages.add(message);
  window.setTimeout(() => recentMessages.delete(message), 2000);

  if (window.$message) {
    window.$message.error(message);
    return;
  }
  console.error(`[request] ${message}`);
};

/** token 失效只处理一次，清除登录态并回到登录页。 */
const triggerUnauthorized = (): void => {
  if (isHandlingUnauthorized) return;
  isHandlingUnauthorized = true;
  unauthorizedHandler?.();
};

/** 从 Axios 异常中提取后端响应。 */
const getErrorResponse = (error: AxiosError<ApiResponse<unknown>>) => {
  return {
    status: error.response?.status,
    body: error.response?.data
  };
};

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000
});

http.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/**
 * 统一请求入口。
 * 成功时直接返回 data，业务失败转换为 ApiError。
 */
export async function request<T>(config: AppRequestConfig): Promise<T> {
  const { showError: shouldShowError = true, ...axiosConfig } = config;

  try {
    const response = await http.request<ApiResponse<T>>(axiosConfig);
    const body = response.data;

    if (body.code === 0) {
      return body.data;
    }

    if (body.code === 1001) {
      triggerUnauthorized();
    } else if (shouldShowError) {
      showError(body.message || '请求失败');
    }

    throw new ApiError(body.code, body.message || '请求失败', response.status);
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }

    if (axios.isAxiosError<ApiResponse<unknown>>(error)) {
      const { status, body } = getErrorResponse(error);
      const code = body?.code ?? -1;
      const message =
        body?.message ||
        (status === 401
          ? '登录已失效，请重新登录'
          : error.code === 'ECONNABORTED'
            ? '请求超时，请稍后重试'
            : '网络异常，请稍后重试');

      if (status === 401 || code === 1001) {
        triggerUnauthorized();
      } else if (shouldShowError) {
        showError(message);
      }

      throw new ApiError(code, message, status);
    }

    if (shouldShowError) {
      showError('网络异常，请稍后重试');
    }
    throw new ApiError(-1, '网络异常，请稍后重试');
  }
}

/** GET 快捷方法 */
export const get = <T>(url: string, config?: Omit<AppRequestConfig, 'url' | 'method'>): Promise<T> =>
  request<T>({ ...config, url, method: 'GET' });

/** POST 快捷方法 */
export const post = <T>(
  url: string,
  data?: unknown,
  config?: Omit<AppRequestConfig, 'url' | 'method' | 'data'>
): Promise<T> => request<T>({ ...config, url, method: 'POST', data });

/** PUT 快捷方法 */
export const put = <T>(
  url: string,
  data?: unknown,
  config?: Omit<AppRequestConfig, 'url' | 'method' | 'data'>
): Promise<T> => request<T>({ ...config, url, method: 'PUT', data });

/** DELETE 快捷方法 */
export const del = <T>(url: string, config?: Omit<AppRequestConfig, 'url' | 'method'>): Promise<T> =>
  request<T>({ ...config, url, method: 'DELETE' });

/** 下载二进制文件（Excel 等），失败时统一提示。 */
export async function downloadFile(
  url: string,
  config?: Omit<AppRequestConfig, 'url' | 'method' | 'responseType'>
): Promise<Blob> {
  try {
    const response = await http.request<Blob>({
      ...config,
      url,
      method: 'GET',
      responseType: 'blob'
    });
    return response.data;
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      triggerUnauthorized();
    }
    showError('文件下载失败，请稍后重试');
    throw new ApiError(-1, '文件下载失败', axios.isAxiosError(error) ? error.response?.status : undefined);
  }
}

import type { DialogApi, LoadingBarApi, MessageApi } from 'naive-ui';

declare global {
  interface Window {
    /** NaiveUI 全局消息 API，由 AppProvider 注入 */
    $message?: MessageApi;
    /** NaiveUI 全局对话框 API */
    $dialog?: DialogApi;
    /** NaiveUI 全局加载条 API */
    $loadingBar?: LoadingBarApi;
  }
}

export {};

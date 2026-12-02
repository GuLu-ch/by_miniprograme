/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** 浏览器标题 */
  readonly VITE_APP_TITLE: string;
  /** 后端接口前缀 */
  readonly VITE_API_BASE_URL: string;
  /** 开发代理目标，仅开发环境使用 */
  readonly VITE_API_PROXY_TARGET?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

declare module '*.vue' {
  import type { DefineComponent } from 'vue';

  const component: DefineComponent<Record<string, unknown>, Record<string, unknown>, unknown>;
  export default component;
}

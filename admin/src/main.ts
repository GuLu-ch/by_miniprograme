import { createApp } from 'vue';
import 'virtual:uno.css';
import '@/styles/index.css';
import App from '@/App.vue';
import { router } from '@/router';
import { setUnauthorizedHandler } from '@/service/request';
import { pinia } from '@/store';
import { useAuthStore } from '@/store/modules/auth';

/** 创建并启动管理端应用。 */
async function bootstrap(): Promise<void> {
  const app = createApp(App);

  app.use(pinia);

  // 请求层不直接依赖 Router/Store，通过注入的回调处理 401
  setUnauthorizedHandler(() => {
    const authStore = useAuthStore(pinia);
    const currentRoute = router.currentRoute.value;
    authStore.resetAuth();

    if (currentRoute.name !== 'login') {
      void router.replace({
        name: 'login',
        query: { redirect: currentRoute.fullPath, expired: '1' }
      });
    }
  });

  app.use(router);
  await router.isReady();
  app.mount('#app');
}

bootstrap().catch((error: unknown) => {
  console.error('[bootstrap] 应用启动失败', error);
  const message = error instanceof Error ? error.message : '应用启动失败，请刷新页面重试';
  document.querySelector('#app')?.replaceChildren(message);
});

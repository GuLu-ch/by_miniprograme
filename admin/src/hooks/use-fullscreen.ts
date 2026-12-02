import { onBeforeUnmount, onMounted, ref } from 'vue';

/** 浏览器全屏状态与切换方法。 */
export function useFullscreen() {
  const isFullscreen = ref(false);

  function syncFullscreen(): void {
    isFullscreen.value = Boolean(document.fullscreenElement);
  }

  onMounted(() => {
    syncFullscreen();
    document.addEventListener('fullscreenchange', syncFullscreen);
  });

  onBeforeUnmount(() => {
    document.removeEventListener('fullscreenchange', syncFullscreen);
  });

  async function toggleFullscreen(): Promise<void> {
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      } else {
        await document.documentElement.requestFullscreen();
      }
    } catch {
      window.$message?.warning('当前浏览器不支持全屏显示');
    }
  }

  return { isFullscreen, toggleFullscreen };
}

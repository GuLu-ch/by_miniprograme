import { onBeforeUnmount, onMounted, ref } from 'vue';

const MOBILE_QUERY = '(max-width: 900px)';

/** 监听移动端断点，用于布局和表格/卡片切换。 */
export function useMobile() {
  const isMobile = ref(false);
  let mediaQuery: MediaQueryList | null = null;

  const update = (event: MediaQueryListEvent | MediaQueryList) => {
    isMobile.value = event.matches;
  };

  onMounted(() => {
    mediaQuery = window.matchMedia(MOBILE_QUERY);
    update(mediaQuery);
    mediaQuery.addEventListener('change', update);
  });

  onBeforeUnmount(() => {
    mediaQuery?.removeEventListener('change', update);
  });

  return isMobile;
}

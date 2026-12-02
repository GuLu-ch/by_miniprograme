<script setup lang="ts">
import GlobalLogo from './global-logo.vue';
import GlobalMenu from './global-menu.vue';

interface Props {
  /** 侧边栏是否折叠 */
  collapsed?: boolean;
}

withDefaults(defineProps<Props>(), {
  collapsed: false
});

const emit = defineEmits<{
  navigate: [];
}>();
</script>

<template>
  <aside class="soy-sider">
    <GlobalLogo :collapsed="collapsed" />
    <div class="soy-sider__menu">
      <GlobalMenu :collapsed="collapsed" @navigate="emit('navigate')" />
    </div>
  </aside>
</template>

<style scoped>
.soy-sider {
  display: flex;
  width: 100%;
  height: 100%;
  flex-direction: column;
  overflow: hidden;
  background: var(--soy-container);
  box-shadow: var(--soy-shadow-sider);
}

.soy-sider__menu {
  min-height: 0;
  flex: 1;
  overflow-x: hidden;
  overflow-y: auto;
}
</style>

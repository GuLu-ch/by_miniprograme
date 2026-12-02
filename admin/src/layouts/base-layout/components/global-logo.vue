<script setup lang="ts">
import SystemLogo from '@/components/system-logo/index.vue';

interface Props {
  /** 侧边栏是否折叠 */
  collapsed?: boolean;
}

withDefaults(defineProps<Props>(), {
  collapsed: false
});
</script>

<template>
  <RouterLink to="/home" class="soy-logo" :class="{ 'soy-logo--collapsed': collapsed }">
    <SystemLogo :size="32" />
    <h1 v-show="!collapsed" class="soy-logo__title">博涯小程序管理后台</h1>
  </RouterLink>
</template>

<style scoped>
.soy-logo {
  display: flex;
  height: 56px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 0 12px;
  overflow: hidden;
  white-space: nowrap;
}

.soy-logo__title {
  margin: 0;
  overflow: hidden;
  color: var(--soy-primary);
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.01em;
  text-overflow: ellipsis;
  transition: color 0.3s;
}

.soy-logo--collapsed {
  padding: 0;
}
</style>

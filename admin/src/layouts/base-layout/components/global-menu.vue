<script setup lang="ts">
import { computed, h } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { NMenu } from 'naive-ui';
import type { MenuOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import { ADMIN_MENU } from '@/router/menu';
import { useAuthStore } from '@/store/modules/auth';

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

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();

const menuOptions = computed<MenuOption[]>(() => {
  const role = authStore.userInfo?.role;
  return ADMIN_MENU.filter((item) => role && item.roles.includes(role)).map((item) => ({
    key: item.routeName,
    label: item.label,
    icon: () => h(AppIcon, { name: item.icon, size: 20 })
  }));
});

const activeKey = computed(() => (typeof route.name === 'string' ? route.name : ''));

/** 点击菜单后跳转；移动端同时关闭抽屉。 */
async function handleSelect(key: string): Promise<void> {
  emit('navigate');
  if (key === route.name) return;
  await router.push({ name: key });
}
</script>

<template>
  <NMenu
    class="soy-menu"
    :value="activeKey"
    :options="menuOptions"
    :collapsed="collapsed"
    :collapsed-width="64"
    :collapsed-icon-size="20"
    :icon-size="20"
    :indent="18"
    :root-indent="16"
    @update:value="handleSelect"
  />
</template>

<style scoped>
.soy-menu {
  padding: 4px 8px 12px;
}
</style>

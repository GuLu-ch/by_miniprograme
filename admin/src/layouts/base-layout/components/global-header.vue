<script setup lang="ts">
import { computed, h } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { NBreadcrumb, NBreadcrumbItem, NButton, NDropdown } from 'naive-ui';
import type { DropdownOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import { useFullscreen } from '@/hooks/use-fullscreen';
import { findMenuPath } from '@/router/menu';
import { useAuthStore } from '@/store/modules/auth';
import type { UserRole } from '@/types/auth';

interface Props {
  /** 是否移动端 */
  isMobile: boolean;
  /** 侧边栏是否折叠 */
  collapsed: boolean;
}

defineProps<Props>();

const emit = defineEmits<{
  'toggle-sider': [];
  refresh: [];
}>();

const ROLE_LABELS: Record<UserRole, string> = {
  admin: '管理员',
  chef: '厨师',
  staff: '员工'
};

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();
const { isFullscreen, toggleFullscreen } = useFullscreen();

const pageTitle = computed(() => route.meta.title || '首页');
const breadcrumbItems = computed(() => {
  if (typeof route.name !== 'string' || route.name === 'home') return [];
  return findMenuPath(route.name).filter((item) => item.label !== pageTitle.value);
});
const roleLabel = computed(() => {
  const role = authStore.userInfo?.role;
  return role ? ROLE_LABELS[role] : '管理员';
});

const userMenuOptions = computed<DropdownOption[]>(() => [
  {
    key: 'profile',
    type: 'render',
    render: () =>
      h('div', { class: 'user-panel' }, [
        h('strong', { class: 'user-panel__name' }, authStore.userInfo?.name || '管理员'),
        h('span', { class: 'user-panel__meta' }, `${roleLabel.value} · ${authStore.userInfo?.phone || '—'}`)
      ])
  },
  { key: 'divider', type: 'divider' },
  { key: 'logout', label: '退出登录' }
]);

/** 顶部用户菜单。 */
function handleUserMenu(key: string | number): void {
  if (key !== 'logout') return;

  window.$dialog?.warning({
    title: '退出登录',
    content: '确定退出当前账号吗？',
    positiveText: '退出',
    negativeText: '取消',
    onPositiveClick: async () => {
      authStore.resetAuth();
      window.$message?.success('已退出登录');
      await router.replace({ name: 'login' });
    }
  });
}
</script>

<template>
  <header class="soy-header">
    <div class="soy-header__left">
      <NButton
        quaternary
        circle
        class="header-icon-btn"
        :title="isMobile ? '打开导航' : collapsed ? '展开菜单' : '收起菜单'"
        @click="emit('toggle-sider')"
      >
        <AppIcon :name="isMobile ? 'menu' : 'panel-left'" :size="18" />
      </NButton>

      <NBreadcrumb class="soy-breadcrumb">
        <NBreadcrumbItem>
          <RouterLink to="/home" class="breadcrumb-home">
            <AppIcon name="home" :size="15" />
            <span>首页</span>
          </RouterLink>
        </NBreadcrumbItem>
        <NBreadcrumbItem v-for="item in breadcrumbItems" :key="item.key">
          <RouterLink v-if="item.routeName" :to="{ name: item.routeName }">{{ item.label }}</RouterLink>
          <span v-else>{{ item.label }}</span>
        </NBreadcrumbItem>
        <NBreadcrumbItem v-if="route.name !== 'home'">{{ pageTitle }}</NBreadcrumbItem>
      </NBreadcrumb>
    </div>

    <div class="soy-header__right">
      <NButton quaternary circle class="header-icon-btn" title="刷新页面" @click="emit('refresh')">
        <AppIcon name="refresh" :size="17" />
      </NButton>

      <NButton
        quaternary
        circle
        class="header-icon-btn header-icon-btn--desktop"
        :title="isFullscreen ? '退出全屏' : '全屏显示'"
        @click="toggleFullscreen"
      >
        <AppIcon name="fullscreen" :size="17" />
      </NButton>

      <NDropdown
        trigger="click"
        :options="userMenuOptions"
        placement="bottom-end"
        @select="handleUserMenu"
      >
        <button class="user-trigger" type="button">
          <span class="user-trigger__avatar">
            <AppIcon name="user" :size="18" />
          </span>
          <span class="user-trigger__name">{{ authStore.userInfo?.name || '管理员' }}</span>
          <AppIcon name="chevron-down" :size="13" class="user-trigger__arrow" />
        </button>
      </NDropdown>
    </div>
  </header>
</template>

<style scoped>
.soy-header {
  position: sticky;
  top: 0;
  z-index: 97;
  display: flex;
  height: var(--soy-header-height);
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  padding: 0 12px;
  background: var(--soy-container);
  box-shadow: var(--soy-shadow-header);
}

.soy-header__left,
.soy-header__right {
  display: flex;
  min-width: 0;
  align-items: center;
}

.soy-header__left {
  gap: 8px;
}

.soy-header__right {
  flex-shrink: 0;
  gap: 2px;
}

.header-icon-btn {
  width: 36px;
  height: 36px;
  color: var(--soy-text-secondary);
}

.soy-breadcrumb {
  margin-left: 4px;
  font-size: 14px;
}

.breadcrumb-home {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--soy-text-muted);
}

.breadcrumb-home:hover {
  color: var(--soy-text);
}

.user-trigger {
  display: flex;
  height: 36px;
  max-width: 190px;
  align-items: center;
  gap: 7px;
  margin-left: 4px;
  padding: 0 8px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--soy-text-secondary);
  cursor: pointer;
  transition: background-color 0.2s;
}

.user-trigger:hover {
  background: rgb(46 51 56 / 9%);
}

.user-trigger__avatar {
  display: inline-flex;
  color: var(--soy-text-secondary);
}

.user-trigger__name {
  overflow: hidden;
  font-size: 14px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-trigger__arrow {
  flex-shrink: 0;
  color: var(--soy-text-muted);
}

@media (max-width: 900px) {
  .soy-header {
    padding: 0 8px;
  }

  .soy-breadcrumb {
    margin-left: 2px;
  }

  .breadcrumb-home span {
    display: none;
  }

  .header-icon-btn--desktop {
    display: none;
  }

  .user-trigger {
    padding: 0 5px;
  }

  .user-trigger__name,
  .user-trigger__arrow {
    display: none;
  }
}
</style>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  NButton,
  NDrawer,
  NDrawerContent,
  NDropdown,
  NTag
} from 'naive-ui';
import type { DropdownOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import { useMobile } from '@/hooks/use-mobile';
import { useAuthStore } from '@/store/modules/auth';
import type { UserRole } from '@/types/auth';
import SidebarMenu from './components/sidebar-menu.vue';

defineOptions({
  name: 'BaseLayout'
});

const ROLE_LABELS: Record<UserRole, string> = {
  admin: '管理员',
  chef: '厨师',
  staff: '员工'
};

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();
const isMobile = useMobile();
const drawerOpen = ref(false);

const pageTitle = computed(() => route.meta.title || '管理后台');
const roleLabel = computed(() => {
  const role = authStore.userInfo?.role;
  return role ? ROLE_LABELS[role] : '—';
});
const avatarText = computed(() => authStore.userInfo?.name?.slice(0, 1) || '博');

const userMenuOptions: DropdownOption[] = [
  {
    label: '退出登录',
    key: 'logout'
  }
];

watch(
  () => route.fullPath,
  () => {
    drawerOpen.value = false;
  }
);

/** 顶部用户菜单。 */
async function handleUserMenu(key: string): Promise<void> {
  if (key !== 'logout') return;

  authStore.resetAuth();
  window.$message?.success('已退出登录');
  await router.replace({ name: 'login' });
}
</script>

<template>
  <div class="admin-layout">
    <aside v-if="!isMobile" class="admin-sidebar">
      <SidebarMenu />
    </aside>

    <NDrawer v-else v-model:show="drawerOpen" :width="280" placement="left">
      <NDrawerContent
        :native-scrollbar="false"
        :closable="false"
        body-content-style="padding: 0;"
        class="mobile-drawer"
      >
        <SidebarMenu @navigate="drawerOpen = false" />
      </NDrawerContent>
    </NDrawer>

    <div class="admin-workspace">
      <header class="admin-header">
        <div class="admin-header__left">
          <NButton
            v-if="isMobile"
            quaternary
            circle
            class="admin-header__menu"
            aria-label="打开导航"
            @click="drawerOpen = true"
          >
            <AppIcon name="menu" :size="19" />
          </NButton>

          <div class="admin-header__title-wrap">
            <span class="admin-header__eyebrow">管理后台</span>
            <h1>{{ pageTitle }}</h1>
          </div>
        </div>

        <div class="admin-header__right">
          <NTag :bordered="false" type="info" size="small" class="admin-header__role">
            {{ roleLabel }}
          </NTag>

          <NDropdown
            trigger="click"
            :options="userMenuOptions"
            placement="bottom-end"
            @select="handleUserMenu"
          >
            <button class="user-trigger" type="button">
              <span class="user-trigger__avatar">{{ avatarText }}</span>
              <span class="user-trigger__name">{{ authStore.userInfo?.name || '管理员' }}</span>
              <AppIcon name="chevron-down" :size="13" class="user-trigger__arrow" />
            </button>
          </NDropdown>
        </div>
      </header>

      <main class="admin-content">
        <RouterView v-slot="{ Component }">
          <Transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </Transition>
        </RouterView>
      </main>
    </div>
  </div>
</template>

<style scoped>
.admin-layout {
  display: flex;
  min-height: 100vh;
  background: #f4f6fa;
}

.admin-sidebar {
  position: sticky;
  top: 0;
  width: 238px;
  height: 100vh;
  flex: 0 0 238px;
  overflow: hidden;
}

.admin-workspace {
  display: flex;
  min-width: 0;
  min-height: 100vh;
  flex: 1;
  flex-direction: column;
}

.admin-header {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  min-height: 64px;
  align-items: center;
  justify-content: space-between;
  padding: 10px clamp(18px, 3vw, 34px);
  border-bottom: 1px solid #e8edf4;
  background: rgb(255 255 255 / 90%);
  backdrop-filter: blur(14px);
}

.admin-header__left,
.admin-header__right {
  display: flex;
  align-items: center;
}

.admin-header__left {
  gap: 12px;
}

.admin-header__right {
  gap: 14px;
}

.admin-header__menu {
  flex-shrink: 0;
}

.admin-header__title-wrap {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.admin-header__eyebrow {
  color: #a3adba;
  font-size: 9.5px;
  font-weight: 600;
  letter-spacing: 0.14em;
  line-height: 1.2;
}

.admin-header__title-wrap h1 {
  margin: 0;
  color: #243142;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: -0.01em;
  line-height: 1.35;
}

.admin-content {
  width: 100%;
  max-width: 1380px;
  margin: 0 auto;
  padding: clamp(20px, 3vw, 32px) clamp(16px, 3vw, 34px) 40px;
}

.user-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 7px 5px 5px;
  border: 1px solid transparent;
  border-radius: 10px;
  background: transparent;
  color: #3e4b5c;
  cursor: pointer;
  transition: background-color 0.18s ease;
}

.user-trigger:hover {
  background: #f3f6fb;
}

.user-trigger__avatar {
  display: flex;
  width: 30px;
  height: 30px;
  align-items: center;
  justify-content: center;
  border-radius: 9px;
  background: linear-gradient(145deg, #e8f0ff, #dce8ff);
  color: #2f6fed;
  font-size: 12px;
  font-weight: 650;
}

.user-trigger__name {
  max-width: 120px;
  overflow: hidden;
  font-size: 12.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-trigger__arrow {
  color: #9aa5b3;
}

.mobile-drawer :deep(.n-drawer-body-content-wrapper) {
  padding: 0;
}

.page-fade-enter-active,
.page-fade-leave-active {
  transition:
    opacity 0.16s ease,
    transform 0.16s ease;
}

.page-fade-enter-from {
  opacity: 0;
  transform: translateY(5px);
}

.page-fade-leave-to {
  opacity: 0;
  transform: translateY(-3px);
}

@media (max-width: 900px) {
  .admin-header {
    min-height: 58px;
    padding: 8px 15px;
  }

  .admin-header__role {
    display: none;
  }

  .admin-content {
    padding: 16px 13px 30px;
  }

  .user-trigger__name,
  .user-trigger__arrow {
    display: none;
  }

  .user-trigger {
    padding: 3px;
  }
}

@media (max-width: 480px) {
  .admin-header__eyebrow {
    display: none;
  }

  .admin-header__title-wrap h1 {
    font-size: 15px;
  }
}
</style>

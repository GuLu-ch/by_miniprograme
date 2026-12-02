<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { NDrawer, NDrawerContent } from 'naive-ui';
import { useMobile } from '@/hooks/use-mobile';
import { ADMIN_MENU } from '@/router/menu';
import GlobalFooter from './components/global-footer.vue';
import GlobalHeader from './components/global-header.vue';
import GlobalSider from './components/global-sider.vue';
import GlobalTab from './components/global-tab.vue';
import type { AppTab } from './types';

defineOptions({
  name: 'BaseLayout'
});

const HOME_TAB: AppTab = {
  name: 'home',
  title: '首页',
  path: '/home',
  icon: 'home',
  fixed: true
};

const route = useRoute();
const router = useRouter();
const isMobile = useMobile();
const collapsed = ref(false);
const drawerOpen = ref(false);
const pageKey = ref(0);
const tabs = ref<AppTab[]>([{ ...HOME_TAB }]);

const activeName = computed(() => (typeof route.name === 'string' ? route.name : 'home'));

/** 当前路由加入标签页，并关闭移动端导航抽屉。 */
function syncCurrentTab(): void {
  drawerOpen.value = false;
  if (typeof route.name !== 'string' || !route.meta.title || route.name === 'login') return;

  const menuItem = ADMIN_MENU.find((item) => item.routeName === route.name);
  const nextTab: AppTab = {
    name: route.name,
    title: route.meta.title,
    path: route.fullPath,
    icon: menuItem?.icon || 'home'
  };
  const existing = tabs.value.find((item) => item.name === nextTab.name);
  if (existing) {
    existing.path = nextTab.path;
  } else {
    tabs.value.push(nextTab);
  }
}

watch(() => route.fullPath, syncCurrentTab, { immediate: true });

watch(isMobile, (mobile) => {
  if (!mobile) drawerOpen.value = false;
});

/** 顶栏按钮：桌面端折叠侧边栏，移动端打开导航抽屉。 */
function toggleSider(): void {
  if (isMobile.value) {
    drawerOpen.value = true;
    return;
  }
  collapsed.value = !collapsed.value;
}

/** 切换标签页。 */
async function selectTab(tab: AppTab): Promise<void> {
  if (tab.name === activeName.value) return;
  await router.push(tab.path);
}

/** 关闭标签页；关闭当前页时回退到相邻标签。 */
async function closeTab(name: string): Promise<void> {
  const index = tabs.value.findIndex((item) => item.name === name);
  const tab = tabs.value[index];
  if (!tab || tab.fixed) return;

  const isActive = name === activeName.value;
  tabs.value.splice(index, 1);
  if (!isActive) return;

  const nextTab = tabs.value[index - 1] ?? tabs.value[index] ?? tabs.value[0];
  if (nextTab) {
    await router.push(nextTab.path);
  }
}

/** 重新挂载当前页面，模拟 Soybean 的页面刷新。 */
function reloadPage(): void {
  pageKey.value += 1;
}
</script>

<template>
  <div class="admin-layout" :class="{ 'admin-layout--collapsed': collapsed && !isMobile }">
    <aside v-if="!isMobile" class="admin-sider">
      <GlobalSider :collapsed="collapsed" />
    </aside>

    <NDrawer v-else v-model:show="drawerOpen" :width="220" placement="left">
      <NDrawerContent
        :native-scrollbar="false"
        :closable="false"
        body-content-style="padding: 0; height: 100%;"
        class="admin-drawer"
      >
        <GlobalSider @navigate="drawerOpen = false" />
      </NDrawerContent>
    </NDrawer>

    <div class="admin-workspace">
      <GlobalHeader
        :is-mobile="isMobile"
        :collapsed="collapsed"
        @toggle-sider="toggleSider"
        @refresh="reloadPage"
      />

      <div class="admin-tab">
        <GlobalTab
          :tabs="tabs"
          :active-name="activeName"
          @select="selectTab"
          @close="closeTab"
          @reload="reloadPage"
        />
      </div>

      <main class="admin-content">
        <RouterView v-slot="{ Component }">
          <Transition name="fade-slide" mode="out-in">
            <component :is="Component" :key="`${route.fullPath}-${pageKey}`" />
          </Transition>
        </RouterView>
      </main>

      <GlobalFooter />
    </div>
  </div>
</template>

<style scoped>
.admin-layout {
  display: flex;
  min-height: 100vh;
  background: var(--soy-layout);
}

.admin-sider {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 99;
  width: var(--soy-sider-width);
  overflow: hidden;
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.admin-layout--collapsed .admin-sider {
  width: var(--soy-sider-collapsed-width);
}

.admin-workspace {
  display: flex;
  min-width: 0;
  min-height: 100vh;
  flex: 1;
  flex-direction: column;
  padding-left: var(--soy-sider-width);
  transition: padding-left 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.admin-layout--collapsed .admin-workspace {
  padding-left: var(--soy-sider-collapsed-width);
}

.admin-tab {
  position: sticky;
  top: var(--soy-header-height);
  z-index: 95;
}

.admin-content {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  padding: 16px;
}

.admin-drawer :deep(.n-drawer-body-content-wrapper) {
  padding: 0;
}

.fade-slide-enter-active,
.fade-slide-leave-active {
  transition:
    opacity 0.22s ease,
    transform 0.22s ease;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateX(20px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}

@media (max-width: 900px) {
  .admin-sider {
    display: none;
  }

  .admin-workspace,
  .admin-layout--collapsed .admin-workspace {
    padding-left: 0;
  }

  .admin-tab {
    display: none;
  }

  .admin-content {
    padding: 12px;
  }
}
</style>

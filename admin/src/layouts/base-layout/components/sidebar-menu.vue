<script setup lang="ts">
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import BrandLogo from '@/components/brand-logo/index.vue';
import AppIcon from '@/components/app-icon/index.vue';
import { ADMIN_MENU } from '@/router/menu';
import { useAuthStore } from '@/store/modules/auth';

const emit = defineEmits<{
  navigate: [];
}>();

const route = useRoute();
const authStore = useAuthStore();

const sections = computed(() => {
  const role = authStore.userInfo?.role;
  return ADMIN_MENU.map((section) => ({
    ...section,
    items: section.items.filter((item) => role && item.roles.includes(role))
  })).filter((section) => section.items.length > 0);
});

function handleNavigate(): void {
  emit('navigate');
}
</script>

<template>
  <div class="sidebar">
    <div class="sidebar__brand">
      <BrandLogo light />
    </div>

    <nav class="sidebar__nav" aria-label="后台导航">
      <section v-for="section in sections" :key="section.title" class="menu-section">
        <p class="menu-section__title">{{ section.title }}</p>
        <RouterLink
          v-for="item in section.items"
          :key="item.routeName"
          :to="{ name: item.routeName }"
          class="menu-item"
          :class="{ 'menu-item--active': route.name === item.routeName }"
          @click="handleNavigate"
        >
          <span class="menu-item__icon">
            <AppIcon :name="item.icon" :size="17" />
          </span>
          <span>{{ item.label }}</span>
        </RouterLink>
      </section>
    </nav>

    <footer class="sidebar__footer">
      <span class="sidebar__status"></span>
      <span>内部管理系统</span>
    </footer>
  </div>
</template>

<style scoped>
.sidebar {
  display: flex;
  height: 100%;
  min-height: 100vh;
  flex-direction: column;
  background:
    radial-gradient(circle at 18% 0%, rgb(74 131 247 / 18%), transparent 32%),
    #13233f;
  color: #fff;
}

.sidebar__brand {
  padding: 24px 22px 22px;
  border-bottom: 1px solid rgb(255 255 255 / 7%);
}

.sidebar__nav {
  flex: 1;
  overflow-y: auto;
  padding: 18px 14px;
}

.menu-section + .menu-section {
  margin-top: 22px;
}

.menu-section__title {
  margin: 0 12px 8px;
  color: rgb(255 255 255 / 32%);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.14em;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-bottom: 4px;
  padding: 10px 12px;
  border-radius: 10px;
  color: rgb(255 255 255 / 62%);
  font-size: 13px;
  transition:
    background-color 0.18s ease,
    color 0.18s ease;
}

.menu-item:hover {
  background: rgb(255 255 255 / 6%);
  color: #fff;
}

.menu-item--active {
  background: linear-gradient(90deg, rgb(59 126 255 / 26%), rgb(59 126 255 / 10%));
  box-shadow: inset 2px 0 #6da2ff;
  color: #fff;
  font-weight: 500;
}

.menu-item__icon {
  display: inline-flex;
  color: currentColor;
}

.sidebar__footer {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 17px 24px;
  border-top: 1px solid rgb(255 255 255 / 6%);
  color: rgb(255 255 255 / 32%);
  font-size: 10.5px;
}

.sidebar__status {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #43c884;
  box-shadow: 0 0 0 3px rgb(67 200 132 / 12%);
}
</style>

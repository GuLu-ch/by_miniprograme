<script setup lang="ts">
import {
  NConfigProvider,
  NDialogProvider,
  NLoadingBarProvider,
  NMessageProvider,
  dateZhCN,
  zhCN
} from 'naive-ui';
import type { GlobalThemeOverrides } from 'naive-ui';
import AppProvider from '@/components/app-provider/index.vue';

defineOptions({
  name: 'App'
});

/** 管理端统一主题变量 */
const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#2f6fed',
    primaryColorHover: '#4b84f4',
    primaryColorPressed: '#1f56c4',
    primaryColorSuppl: '#4b84f4',
    borderRadius: '8px',
    fontFamily:
      'Inter, "PingFang SC", "Microsoft YaHei", "Helvetica Neue", Arial, sans-serif'
  },
  Button: {
    borderRadiusMedium: '8px',
    borderRadiusLarge: '10px'
  },
  Card: {
    borderRadius: '16px'
  }
};
</script>

<template>
  <NConfigProvider :locale="zhCN" :date-locale="dateZhCN" :theme-overrides="themeOverrides">
    <NLoadingBarProvider>
      <NDialogProvider>
        <NMessageProvider>
          <AppProvider>
            <RouterView />
          </AppProvider>
        </NMessageProvider>
      </NDialogProvider>
    </NLoadingBarProvider>
  </NConfigProvider>
</template>

<style scoped></style>

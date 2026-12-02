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

/**
 * 管理端统一主题变量。
 * 主色、圆角与阴影对齐 Soybean Admin（NaiveUI 版）默认主题。
 */
const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#646cff',
    primaryColorHover: '#7c83ff',
    primaryColorPressed: '#4b53d6',
    primaryColorSuppl: '#7c83ff',
    infoColor: '#2080f0',
    successColor: '#52c41a',
    warningColor: '#faad14',
    errorColor: '#f5222d',
    borderRadius: '6px',
    borderRadiusSmall: '4px',
    fontFamily: "'PingFang SC', 'Microsoft YaHei', 'Helvetica Neue', Arial, sans-serif"
  },
  Button: {
    borderRadiusMedium: '6px',
    borderRadiusLarge: '6px'
  },
  Card: {
    borderRadius: '6px'
  },
  Menu: {
    borderRadius: '6px',
    itemHeight: '42px',
    itemColorHover: 'rgb(243, 243, 245)',
    itemColorActive: 'rgb(100 108 255 / 10%)',
    itemColorActiveHover: 'rgb(100 108 255 / 10%)',
    itemColorActiveCollapsed: 'rgb(100 108 255 / 10%)',
    itemTextColor: 'rgb(51, 54, 57)',
    itemTextColorActive: '#646cff',
    itemTextColorActiveHover: '#646cff',
    itemTextColorChildActive: '#646cff',
    itemTextColorChildActiveHover: '#646cff',
    itemIconColor: 'rgb(31, 34, 37)',
    itemIconColorActive: '#646cff',
    itemIconColorActiveHover: '#646cff',
    itemIconColorChildActive: '#646cff',
    itemIconColorChildActiveHover: '#646cff',
    groupTextColor: 'rgb(118, 124, 130)'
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

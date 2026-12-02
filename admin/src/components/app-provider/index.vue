<script setup lang="ts">
import { onUnmounted } from 'vue';
import { useDialog, useLoadingBar, useMessage } from 'naive-ui';

/**
 * 把 NaiveUI 的 message/dialog/loadingBar 挂到 window，
 * 供请求层和路由守卫在组件外调用。
 */
const message = useMessage();
const dialog = useDialog();
const loadingBar = useLoadingBar();

window.$message = message;
window.$dialog = dialog;
window.$loadingBar = loadingBar;

onUnmounted(() => {
  delete window.$message;
  delete window.$dialog;
  delete window.$loadingBar;
});
</script>

<template>
  <slot />
</template>

<style scoped></style>

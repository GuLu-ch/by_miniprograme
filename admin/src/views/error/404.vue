<script setup lang="ts">
import { useRouter } from 'vue-router';
import { NButton, NResult } from 'naive-ui';

defineOptions({
  name: 'NotFoundPage'
});

const router = useRouter();
</script>

<template>
  <div class="error-page">
    <NResult status="404" title="页面不存在" description="访问地址有误，或页面已被移除。">
      <template #footer>
        <NButton type="primary" @click="router.replace('/home')">返回首页</NButton>
      </template>
    </NResult>
  </div>
</template>

<style scoped>
.error-page {
  display: flex;
  min-height: 100vh;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: var(--soy-layout);
}
</style>

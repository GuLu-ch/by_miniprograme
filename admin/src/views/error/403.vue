<script setup lang="ts">
import { useRouter } from 'vue-router';
import { NButton, NResult } from 'naive-ui';

defineOptions({
  name: 'ForbiddenPage'
});

const router = useRouter();
</script>

<template>
  <div class="error-page">
    <NResult status="403" title="无权访问" description="当前账号没有访问该页面的权限。">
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

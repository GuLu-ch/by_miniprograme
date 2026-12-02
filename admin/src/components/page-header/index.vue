<script setup lang="ts">
interface Props {
  title: string;
  description?: string;
}

withDefaults(defineProps<Props>(), {
  description: ''
});
</script>

<template>
  <header class="page-header">
    <div class="page-header__main">
      <h2>{{ title }}</h2>
      <p v-if="description">{{ description }}</p>
    </div>
    <div class="page-header__actions">
      <slot name="actions"></slot>
    </div>
  </header>
</template>

<style scoped>
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.page-header h2 {
  margin: 0;
  color: var(--soy-text);
  font-size: 18px;
  font-weight: 500;
  letter-spacing: 0;
  line-height: 1.4;
}

.page-header p {
  margin: 4px 0 0;
  color: var(--soy-text-muted);
  font-size: 14px;
  line-height: 1.6;
}

.page-header__actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 8px;
}

@media (max-width: 560px) {
  .page-header {
    align-items: stretch;
    flex-direction: column;
    gap: 12px;
  }

  .page-header__actions :deep(.n-button) {
    flex: 1;
  }
}
</style>

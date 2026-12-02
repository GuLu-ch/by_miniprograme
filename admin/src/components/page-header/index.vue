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
    <div>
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
  gap: 18px;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
  color: #253244;
  font-size: clamp(21px, 2vw, 25px);
  font-weight: 650;
  letter-spacing: -0.025em;
}

.page-header p {
  margin: 7px 0 0;
  color: #8b97a6;
  font-size: 12.5px;
  line-height: 1.65;
}

.page-header__actions {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-shrink: 0;
}

@media (max-width: 560px) {
  .page-header {
    align-items: stretch;
    flex-direction: column;
    gap: 13px;
  }

  .page-header__actions :deep(.n-button) {
    flex: 1;
  }
}
</style>

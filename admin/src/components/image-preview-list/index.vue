<script setup lang="ts">
import { NImage } from 'naive-ui';

interface Props {
  urls: string[];
  size?: number;
}

withDefaults(defineProps<Props>(), {
  size: 46
});
</script>

<template>
  <div v-if="urls.length" class="image-preview-list">
    <NImage
      v-for="url in urls"
      :key="url"
      :src="url"
      :width="size"
      :height="size"
      object-fit="cover"
      class="image-preview-list__item"
    />
  </div>
  <span v-else class="image-preview-list__empty">无图片</span>
</template>

<style scoped>
.image-preview-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.image-preview-list__item {
  overflow: hidden;
  border: 1px solid var(--soy-border);
  border-radius: 5px;
}

.image-preview-list__empty {
  color: var(--soy-text-muted);
  font-size: 12px;
}
</style>

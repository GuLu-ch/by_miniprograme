<script setup lang="ts">
import { computed, ref, watch } from 'vue';

interface Props {
  /** 头像地址 */
  src?: string;
  /** 姓名，用于无头像时展示首字 */
  name: string;
  /** 头像尺寸 */
  size?: number;
}

const props = withDefaults(defineProps<Props>(), {
  src: '',
  size: 36
});

const loadFailed = ref(false);
const showImage = computed(() => Boolean(props.src) && !loadFailed.value);
const initial = computed(() => props.name.trim().slice(0, 1) || '员');

watch(
  () => props.src,
  () => {
    loadFailed.value = false;
  }
);
</script>

<template>
  <span
    class="user-avatar"
    :style="{
      width: `${size}px`,
      height: `${size}px`,
      fontSize: `${Math.round(size * 0.4)}px`
    }"
  >
    <img v-if="showImage" :src="src" :alt="name" @error="loadFailed = true" />
    <span v-else>{{ initial }}</span>
  </span>
</template>

<style scoped>
.user-avatar {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
  font-weight: 600;
  line-height: 1;
}

.user-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
</style>

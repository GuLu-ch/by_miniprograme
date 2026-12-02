<script setup lang="ts">
interface Props {
  /** 图标尺寸，单位 px */
  size?: number;
}

const props = withDefaults(defineProps<Props>(), {
  size: 32
});
</script>

<template>
  <span
    class="system-logo"
    :style="{ width: `${props.size}px`, height: `${props.size}px`, fontSize: `${Math.round(props.size * 0.5)}px` }"
    aria-hidden="true"
  >
    博
  </span>
</template>

<style scoped>
.system-logo {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: linear-gradient(135deg, #646cff 0%, #4b53d6 100%);
  box-shadow: 0 4px 10px rgb(100 108 255 / 24%);
  color: #fff;
  font-weight: 700;
  line-height: 1;
}
</style>

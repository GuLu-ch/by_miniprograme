<script setup lang="ts">
interface Props {
  /** 是否使用浅色文字，用于深色背景 */
  light?: boolean;
}

withDefaults(defineProps<Props>(), {
  light: false
});
</script>

<template>
  <div class="brand-logo">
    <div class="brand-logo__mark">博</div>
    <div class="brand-logo__text" :class="{ 'brand-logo__text--light': light }">
      <strong>博涯小程序</strong>
      <span>管理后台</span>
    </div>
  </div>
</template>

<style scoped>
.brand-logo {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-logo__mark {
  display: flex;
  width: 44px;
  height: 44px;
  align-items: center;
  justify-content: center;
  border-radius: 13px;
  background: linear-gradient(145deg, #2f6fed, #1f56c4);
  box-shadow: 0 8px 20px rgb(47 111 237 / 28%);
  color: #fff;
  font-size: 21px;
  font-weight: 700;
}

.brand-logo__text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
  color: #1f2733;
}

.brand-logo__text strong {
  font-size: 17px;
  letter-spacing: 0.04em;
}

.brand-logo__text span {
  margin-top: 3px;
  color: #7b8797;
  font-size: 11px;
  letter-spacing: 0.18em;
}

.brand-logo__text--light {
  color: #fff;
}

.brand-logo__text--light span {
  color: rgb(255 255 255 / 65%);
}
</style>

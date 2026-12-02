<script setup lang="ts">
const currentYear = new Date().getFullYear();
</script>

<template>
  <footer class="soy-footer">
    <span>Copyright © {{ currentYear }} 博涯小程序管理后台</span>
  </footer>
</template>

<style scoped>
.soy-footer {
  display: flex;
  height: var(--soy-footer-height);
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  background: var(--soy-container);
  color: var(--soy-text-muted);
  font-size: 13px;
}

@media (max-width: 900px) {
  .soy-footer {
    font-size: 12px;
  }
}
</style>

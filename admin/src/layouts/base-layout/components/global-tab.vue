<script setup lang="ts">
import { nextTick, ref, watch } from 'vue';
import { NButton } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import { useFullscreen } from '@/hooks/use-fullscreen';
import type { AppTab } from '../types';

interface Props {
  /** 已打开的标签页 */
  tabs: AppTab[];
  /** 当前激活的标签 name */
  activeName: string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  select: [tab: AppTab];
  close: [name: string];
  reload: [];
}>();

const { isFullscreen, toggleFullscreen } = useFullscreen();
const scrollRef = ref<HTMLElement | null>(null);

/** 滚动标签栏，让当前激活标签保持可见（Soybean 同款行为）。 */
async function scrollActiveTabIntoView(): Promise<void> {
  await nextTick();
  const container = scrollRef.value;
  const target = container?.querySelector<HTMLElement>(
    `[data-tab-name="${props.activeName}"]`
  );
  if (!container || !target) return;

  const containerRect = container.getBoundingClientRect();
  const targetRect = target.getBoundingClientRect();
  const delta =
    targetRect.left - containerRect.left - (containerRect.width - targetRect.width) / 2;
  container.scrollBy({ left: delta, behavior: 'smooth' });
}

watch(
  () => [props.activeName, props.tabs.length],
  () => {
    void scrollActiveTabIntoView();
  },
  { immediate: true }
);
</script>

<template>
  <div class="soy-tab">
    <div ref="scrollRef" class="soy-tab__scroll">
      <div class="soy-tab__list">
        <div
          v-for="tab in tabs"
          :key="tab.name"
          class="soy-tab__item"
          :class="{ 'soy-tab__item--active': tab.name === activeName }"
          :data-tab-name="tab.name"
          role="tab"
          :aria-selected="tab.name === activeName"
          @click="emit('select', tab)"
        >
          <AppIcon :name="tab.icon" :size="15" class="soy-tab__icon" />
          <span class="soy-tab__label">{{ tab.title }}</span>
          <button
            v-if="!tab.fixed"
            class="soy-tab__close"
            type="button"
            :aria-label="`关闭${tab.title}`"
            @click.stop="emit('close', tab.name)"
          >
            <AppIcon name="close" :size="12" />
          </button>
        </div>
      </div>
    </div>

    <div class="soy-tab__actions">
      <NButton quaternary circle class="tab-icon-btn" title="刷新当前页" @click="emit('reload')">
        <AppIcon name="refresh" :size="16" />
      </NButton>
      <NButton
        quaternary
        circle
        class="tab-icon-btn"
        :title="isFullscreen ? '退出全屏' : '全屏显示'"
        @click="toggleFullscreen"
      >
        <AppIcon name="fullscreen" :size="16" />
      </NButton>
    </div>
  </div>
</template>

<style scoped>
.soy-tab {
  display: flex;
  height: var(--soy-tab-height);
  flex-shrink: 0;
  align-items: center;
  background: var(--soy-container);
  box-shadow: var(--soy-shadow-tab);
}

.soy-tab__scroll {
  min-width: 0;
  height: 100%;
  flex: 1;
  overflow-x: auto;
  overflow-y: hidden;
  padding: 0 16px;
  scrollbar-width: none;
}

.soy-tab__scroll::-webkit-scrollbar {
  display: none;
}

.soy-tab__list {
  display: flex;
  height: 100%;
  min-width: max-content;
  align-items: flex-end;
}

.soy-tab__item {
  position: relative;
  display: inline-flex;
  height: 36px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-right: -18px;
  padding: 6px 24px;
  border-top-left-radius: 6px;
  border-top-right-radius: 6px;
  color: var(--soy-text-muted);
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color 0.2s,
    color 0.2s;
}

.soy-tab__item::after {
  position: absolute;
  top: 10px;
  right: 7px;
  width: 1px;
  height: 16px;
  background: #1f2225;
  content: '';
  opacity: 0.12;
}

.soy-tab__item:hover {
  background: #f0f1f3;
  color: var(--soy-text-secondary);
}

.soy-tab__item:hover::after,
.soy-tab__item--active::after {
  opacity: 0;
}

.soy-tab__item--active {
  z-index: 1;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

/* 标签底部两侧的弧形过渡，模拟 Soybean 的 chrome 标签 */
.soy-tab__item--active::before {
  position: absolute;
  bottom: 0;
  left: -8px;
  width: 8px;
  height: 8px;
  background: radial-gradient(circle at 0 0, transparent 8px, var(--soy-primary-color1) 8px);
  content: '';
}

.soy-tab__icon {
  flex-shrink: 0;
}

.soy-tab__label {
  max-width: 180px;
  overflow: hidden;
  font-size: 14px;
  text-overflow: ellipsis;
}

.soy-tab__close {
  display: inline-flex;
  width: 17px;
  height: 17px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: inherit;
  cursor: pointer;
  opacity: 0.7;
  transition:
    background-color 0.2s,
    color 0.2s,
    opacity 0.2s;
}

.soy-tab__close:hover {
  background: var(--soy-primary);
  color: #fff;
  opacity: 1;
}

.soy-tab__actions {
  display: flex;
  height: 100%;
  flex-shrink: 0;
  align-items: center;
  gap: 2px;
  padding: 0 8px;
}

.tab-icon-btn {
  width: 32px;
  height: 32px;
  color: var(--soy-text-secondary);
}
</style>

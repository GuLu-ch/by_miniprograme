<script setup lang="ts">
import { computed } from 'vue';

interface Props {
  name: string;
  size?: number | string;
}

const props = withDefaults(defineProps<Props>(), {
  size: 18
});

/** 管理端使用的线性图标路径，避免引入整套图标库。 */
const ICON_PATHS: Record<string, string[]> = {
  home: ['M3 10.5 12 3l9 7.5', 'M5 9.5V21h14V9.5', 'M9 21v-6h6v6'],
  users: [
    'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2',
    'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
    'M22 21v-2a4 4 0 0 0-3-3.87',
    'M16 3.13a4 4 0 0 1 0 7.75'
  ],
  building: [
    'M4 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16',
    'M16 9h2a2 2 0 0 1 2 2v10',
    'M8 7h4M8 11h4M8 15h4M8 21v-2h4v2',
    'M2 21h20'
  ],
  canteen: [
    'M4 11h16',
    'M5 11a7 7 0 0 0 14 0',
    'M12 3v2',
    'M9 6c0 1.4 1 2.4 3 2.4S15 7.4 15 6',
    'M8 21h8M12 18v3'
  ],
  'chevron-down': ['m6 9 6 6 6-6'],
  menu: ['M4 7h16M4 12h16M4 17h16'],
  plus: ['M12 5v14M5 12h14'],
  search: ['M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z', 'm21 21-4.35-4.35'],
  logout: ['M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4', 'm16 17 5-5-5-5', 'M21 12H9'],
  refresh: ['M20 11a8.1 8.1 0 0 0-15.5-4M4 4v5h5', 'M4 13a8.1 8.1 0 0 0 15.5 4M20 20v-5h-5'],
  edit: ['M12 20h9', 'M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z'],
  key: ['M21 2l-2 2', 'M15.5 8.5 19 5l2 2-3.5 3.5', 'M10.5 13.5a5 5 0 1 1-7 7 5 5 0 0 1 7-7Z', 'm10.5 13.5 5-5']
};

const paths = computed(() => ICON_PATHS[props.name] ?? []);
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.8"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path v-for="path in paths" :key="path" :d="path" />
  </svg>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { NButton, NTag } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import {
  addDays,
  currentMonday,
  formatWeekRange,
  isCurrentWeek,
  mondayOf
} from '@/utils/date';

interface Props {
  /** 周一日期 YYYY-MM-DD */
  modelValue: string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  'update:modelValue': [value: string];
}>();

const rangeText = computed(() => formatWeekRange(props.modelValue));
const current = computed(() => isCurrentWeek(props.modelValue));

function shiftWeek(offset: number): void {
  emit('update:modelValue', mondayOf(addDays(props.modelValue, offset * 7)));
}

function goCurrentWeek(): void {
  emit('update:modelValue', currentMonday());
}
</script>

<template>
  <div class="week-picker">
    <NButton quaternary circle size="small" title="上一周" @click="shiftWeek(-1)">
      <AppIcon name="chevron-left" :size="17" />
    </NButton>

    <div class="week-picker__label">
      <strong>{{ rangeText }}</strong>
      <NTag v-if="current" size="small" :bordered="false" type="success">本周</NTag>
    </div>

    <NButton quaternary circle size="small" title="下一周" @click="shiftWeek(1)">
      <AppIcon name="chevron-right" :size="17" />
    </NButton>

    <NButton class="week-picker__reset" size="small" secondary :disabled="current" @click="goCurrentWeek">
      回到本周
    </NButton>
  </div>
</template>

<style scoped>
.week-picker {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.week-picker__label {
  display: flex;
  min-width: 190px;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.week-picker__label strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
}

@media (max-width: 560px) {
  .week-picker__label {
    min-width: 0;
    flex: 1;
  }

  .week-picker__reset {
    display: none;
  }
}
</style>

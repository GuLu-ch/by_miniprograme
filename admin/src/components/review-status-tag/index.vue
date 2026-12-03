<script setup lang="ts">
import { computed } from 'vue';
import { NTag } from 'naive-ui';
import type { ReviewStatus } from '@/service/api/checkin';

interface Props {
  status: ReviewStatus;
}

const props = defineProps<Props>();

const meta = computed(() => {
  if (props.status === 'approved') return { label: '已通过', type: 'success' as const };
  if (props.status === 'rejected') return { label: '已驳回', type: 'error' as const };
  return { label: '待审核', type: 'warning' as const };
});
</script>

<template>
  <NTag size="small" :bordered="false" :type="meta.type">{{ meta.label }}</NTag>
</template>

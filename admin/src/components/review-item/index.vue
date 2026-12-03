<script setup lang="ts">
import ImagePreviewList from '@/components/image-preview-list/index.vue';
import ReviewStatusTag from '@/components/review-status-tag/index.vue';
import type { ReviewStatus } from '@/service/api/checkin';

interface Props {
  title: string;
  subtitle?: string;
  status: ReviewStatus;
  time?: string;
  images?: string[];
  rejectReason?: string | null;
}

withDefaults(defineProps<Props>(), {
  subtitle: '',
  time: '',
  images: () => [],
  rejectReason: null
});
</script>

<template>
  <article class="review-item card-wrapper">
    <header class="review-item__head">
      <div class="review-item__title">
        <strong>{{ title }}</strong>
        <span v-if="subtitle">{{ subtitle }}</span>
      </div>
      <ReviewStatusTag :status="status" />
    </header>

    <div class="review-item__body">
      <slot />
    </div>

    <div v-if="images?.length" class="review-item__images">
      <ImagePreviewList :urls="images" />
    </div>

    <p v-if="rejectReason" class="review-item__reject">驳回原因：{{ rejectReason }}</p>

    <footer class="review-item__footer">
      <span class="review-item__time">{{ time }}</span>
      <div class="review-item__actions">
        <slot name="actions" />
      </div>
    </footer>
  </article>
</template>

<style scoped>
.review-item {
  padding: 16px 18px;
  border-radius: 6px;
  background: #fff;
}

.review-item__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.review-item__title {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;
}

.review-item__title strong {
  overflow: hidden;
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.review-item__title span {
  color: var(--soy-text-muted);
  font-size: 12px;
}

.review-item__body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 12px;
  color: var(--soy-text-secondary);
  font-size: 13px;
  line-height: 1.7;
}

.review-item__images {
  margin-top: 10px;
}

.review-item__reject {
  margin: 10px 0 0;
  padding: 8px 10px;
  border-radius: 5px;
  background: #fff2f0;
  color: #cf1322;
  font-size: 12px;
  line-height: 1.6;
}

.review-item__footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--soy-border);
}

.review-item__time {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.review-item__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

@media (max-width: 700px) {
  .review-item__head,
  .review-item__footer {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

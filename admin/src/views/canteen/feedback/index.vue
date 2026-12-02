<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NEmpty,
  NInput,
  NPagination,
  NSelect,
  NSpin,
  NTag
} from 'naive-ui';
import type { SelectOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { fetchFeedbackList, updateFeedbackStatus } from '@/service/api/canteen';
import type { Feedback, FeedbackStatus } from '@/service/api/canteen';
import { formatDateTimeText } from '@/utils/date';

defineOptions({
  name: 'CanteenFeedbackPage'
});

const STATUS_META: Record<
  FeedbackStatus,
  { label: string; type: 'warning' | 'info' | 'success' }
> = {
  pending: { label: '待处理', type: 'warning' },
  read: { label: '已查看', type: 'info' },
  resolved: { label: '已处理', type: 'success' }
};

const statusOptions: SelectOption[] = [
  { label: '待处理', value: 'pending' },
  { label: '已查看', value: 'read' },
  { label: '已处理', value: 'resolved' }
];

const loading = ref(false);
const list = ref<Feedback[]>([]);
const total = ref(0);
const updatingId = ref<number | null>(null);

const filters = reactive<{
  status: FeedbackStatus | null;
  keyword: string;
}>({
  status: null,
  keyword: ''
});

const pagination = reactive({
  page: 1,
  pageSize: 10
});

const pendingCountOnPage = computed(
  () => list.value.filter((item) => item.status === 'pending').length
);

async function loadFeedback(): Promise<void> {
  loading.value = true;
  try {
    const result = await fetchFeedbackList({
      page: pagination.page,
      pageSize: pagination.pageSize,
      status: filters.status ?? undefined,
      keyword: filters.keyword
    });
    list.value = result.list;
    total.value = result.total;
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

function handleSearch(): void {
  pagination.page = 1;
  void loadFeedback();
}

function handleReset(): void {
  filters.status = null;
  filters.keyword = '';
  handleSearch();
}

function handleStatusFilter(): void {
  pagination.page = 1;
  void loadFeedback();
}

/** 标记已读 / 已处理。 */
async function changeStatus(item: Feedback, status: FeedbackStatus): Promise<void> {
  if (updatingId.value !== null) return;
  updatingId.value = item.id;
  try {
    await updateFeedbackStatus(item.id, status);
    window.$message?.success(status === 'resolved' ? '反馈已标记为已处理' : '反馈已标记为已查看');
    await loadFeedback();
  } catch {
    // 请求层已统一提示
  } finally {
    updatingId.value = null;
  }
}

function pageChange(page: number): void {
  pagination.page = page;
  void loadFeedback();
}

function pageSizeChange(pageSize: number): void {
  pagination.pageSize = pageSize;
  pagination.page = 1;
  void loadFeedback();
}

onMounted(loadFeedback);
</script>

<template>
  <div class="feedback-page">
    <PageHeader
      title="意见反馈"
      description="员工提交的食堂意见会匿名展示，处理状态仅用于内部跟踪。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <div class="toolbar">
        <NInput
          v-model:value="filters.keyword"
          clearable
          placeholder="搜索反馈内容"
          class="toolbar__search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        >
          <template #prefix>
            <AppIcon name="search" :size="15" />
          </template>
        </NInput>

        <NSelect
          v-model:value="filters.status"
          :options="statusOptions"
          clearable
          placeholder="全部状态"
          class="toolbar__select"
          @update:value="handleStatusFilter"
        />

        <NButton type="primary" secondary @click="handleSearch">查询</NButton>
        <NButton quaternary @click="handleReset">重置</NButton>

        <span class="toolbar__count">共 {{ total }} 条</span>
      </div>
      <p class="toolbar__tip">
        本页待处理 {{ pendingCountOnPage }} 条；反馈内容匿名展示，不包含提交人信息。
      </p>
    </NCard>

    <NSpin :show="loading">
      <div v-if="list.length" class="feedback-list">
        <article v-for="item in list" :key="item.id" class="feedback-card card-wrapper">
          <header class="feedback-card__head">
            <div class="feedback-card__meta">
              <span class="feedback-card__id">#{{ item.id }}</span>
              <NTag size="small" :bordered="false" :type="STATUS_META[item.status].type">
                {{ STATUS_META[item.status].label }}
              </NTag>
            </div>
            <span class="feedback-card__time">{{ formatDateTimeText(item.createdAt) }}</span>
          </header>

          <p class="feedback-card__content">{{ item.content }}</p>

          <footer class="feedback-card__footer">
            <span class="feedback-card__anonymous">
              <AppIcon name="shield" :size="13" />
              匿名反馈
            </span>
            <div class="feedback-card__actions">
              <NButton
                v-if="item.status === 'pending'"
                size="small"
                secondary
                :loading="updatingId === item.id"
                @click="changeStatus(item, 'read')"
              >
                标记已查看
              </NButton>
              <NButton
                v-if="item.status !== 'resolved'"
                size="small"
                type="primary"
                secondary
                :loading="updatingId === item.id"
                @click="changeStatus(item, 'resolved')"
              >
                标记已处理
              </NButton>
            </div>
          </footer>
        </article>
      </div>

      <NCard v-else :bordered="false" class="card-wrapper">
        <NEmpty description="暂无反馈" class="empty-state" />
      </NCard>
    </NSpin>

    <div v-if="total > 0" class="pagination-wrap">
      <NPagination
        :page="pagination.page"
        :page-size="pagination.pageSize"
        :item-count="total"
        :page-sizes="[10, 20, 50]"
        show-size-picker
        @update:page="pageChange"
        @update:page-size="pageSizeChange"
      />
    </div>
  </div>
</template>

<style scoped>
.feedback-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.toolbar__search {
  width: 260px;
}

.toolbar__select {
  width: 150px;
}

.toolbar__count {
  flex: 1;
  color: var(--soy-text-muted);
  font-size: 12px;
  text-align: right;
}

.toolbar__tip {
  margin: 12px 0 0;
  color: var(--soy-text-muted);
  font-size: 12px;
}

.feedback-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feedback-card {
  padding: 16px 18px;
  border-radius: 6px;
  background: #fff;
}

.feedback-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.feedback-card__meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.feedback-card__id {
  color: #b4bbc6;
  font-size: 11.5px;
}

.feedback-card__time {
  color: var(--soy-text-muted);
  font-size: 12px;
}

.feedback-card__content {
  margin: 12px 0 14px;
  color: var(--soy-text-secondary);
  font-size: 14px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.feedback-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--soy-border);
}

.feedback-card__anonymous {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #a4acb8;
  font-size: 11.5px;
}

.feedback-card__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 6px;
}

.empty-state {
  padding: 34px 0;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
}

@media (max-width: 700px) {
  .toolbar__search,
  .toolbar__select {
    width: 100%;
  }

  .toolbar__count {
    text-align: left;
  }

  .feedback-card__head,
  .feedback-card__footer {
    align-items: flex-start;
    flex-direction: column;
  }

  .feedback-card__actions {
    width: 100%;
    justify-content: flex-start;
  }

  .pagination-wrap {
    justify-content: center;
    overflow-x: auto;
  }
}
</style>

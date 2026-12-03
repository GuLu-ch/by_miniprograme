<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NEmpty,
  NPagination,
  NSelect,
  NSpin
} from 'naive-ui';
import type { SelectOption } from 'naive-ui';
import PageHeader from '@/components/page-header/index.vue';
import ReviewItem from '@/components/review-item/index.vue';
import ReviewRejectModal from '@/components/review-reject-modal/index.vue';
import { fetchLeaves, reviewLeave } from '@/service/api/checkin';
import type { LeaveRecord, ReviewStatus } from '@/service/api/checkin';
import { formatDateTimeText } from '@/utils/date';

defineOptions({
  name: 'CheckinLeavesPage'
});

const statusOptions: SelectOption[] = [
  { label: '待审核', value: 'pending' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' }
];

const loading = ref(false);
const list = ref<LeaveRecord[]>([]);
const total = ref(0);
const reviewingId = ref<number | null>(null);
const rejectVisible = ref(false);
const rejectLoading = ref(false);
const rejectTarget = ref<LeaveRecord | null>(null);

const filters = reactive<{
  status: ReviewStatus | null;
}>({
  status: 'pending'
});

const pagination = reactive({
  page: 1,
  pageSize: 10
});

async function loadLeaves(): Promise<void> {
  loading.value = true;
  try {
    const result = await fetchLeaves({
      status: filters.status ?? undefined,
      page: pagination.page,
      pageSize: pagination.pageSize
    });
    list.value = result.list;
    total.value = result.total;
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

function handleStatus(value: ReviewStatus | null): void {
  filters.status = value;
  pagination.page = 1;
  void loadLeaves();
}

function changePage(page: number): void {
  pagination.page = page;
  void loadLeaves();
}

function changePageSize(pageSize: number): void {
  pagination.pageSize = pageSize;
  pagination.page = 1;
  void loadLeaves();
}

async function review(
  item: LeaveRecord,
  status: 'approved' | 'rejected',
  reason?: string
): Promise<void> {
  if (reviewingId.value !== null) return;
  reviewingId.value = item.id;
  try {
    await reviewLeave(item.id, {
      status,
      rejectReason: status === 'rejected' ? reason : undefined
    });
    window.$message?.success(status === 'approved' ? '请假已通过' : '请假已驳回');
    rejectVisible.value = false;
    rejectTarget.value = null;
    await loadLeaves();
  } catch {
    // 请求层已统一提示
  } finally {
    reviewingId.value = null;
  }
}

function approve(item: LeaveRecord): void {
  void review(item, 'approved');
}

function openReject(item: LeaveRecord): void {
  rejectTarget.value = item;
  rejectVisible.value = true;
}

function submitReject(reason: string): void {
  if (!rejectTarget.value) return;
  rejectLoading.value = true;
  void review(rejectTarget.value, 'rejected', reason).finally(() => {
    rejectLoading.value = false;
  });
}

onMounted(loadLeaves);
</script>

<template>
  <div class="leaves-page">
    <PageHeader
      title="请假审核"
      description="审核女性员工提交的运动请假，每月最多一次、最长一周。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <div class="toolbar">
        <NSelect
          v-model:value="filters.status"
          :options="statusOptions"
          clearable
          placeholder="全部状态"
          class="toolbar__select"
          @update:value="handleStatus"
        />
        <span class="toolbar__summary">共 {{ total }} 条请假记录</span>
      </div>

      <NSpin :show="loading">
        <div v-if="list.length" class="review-list">
          <ReviewItem
            v-for="item in list"
            :key="item.id"
            :title="item.userName || '未知员工'"
            :subtitle="`请假月份 ${item.month}`"
            :status="item.status"
            :time="formatDateTimeText(item.createdAt)"
            :reject-reason="item.rejectReason"
          >
            <p class="leave-range">请假日期：{{ item.startDate }} 至 {{ item.endDate }}</p>

            <template #actions>
              <template v-if="item.status === 'pending'">
                <NButton
                  size="small"
                  type="primary"
                  secondary
                  :loading="reviewingId === item.id"
                  @click="approve(item)"
                >
                  通过
                </NButton>
                <NButton
                  size="small"
                  quaternary
                  type="error"
                  :disabled="reviewingId !== null"
                  @click="openReject(item)"
                >
                  驳回
                </NButton>
              </template>
            </template>
          </ReviewItem>
        </div>

        <NCard v-else :bordered="false">
          <NEmpty description="暂无请假审核记录" class="empty-state" />
        </NCard>
      </NSpin>

      <div v-if="total > 0" class="pagination-wrap">
        <NPagination
          :page="pagination.page"
          :page-size="pagination.pageSize"
          :item-count="total"
          :page-sizes="[10, 20, 50]"
          show-size-picker
          @update:page="changePage"
          @update:page-size="changePageSize"
        />
      </div>
    </NCard>

    <ReviewRejectModal
      v-model:show="rejectVisible"
      title="驳回请假"
      :loading="rejectLoading"
      @confirm="submitReject"
    />
  </div>
</template>

<style scoped>
.leaves-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 14px;
}

.toolbar__select {
  width: 150px;
}

.toolbar__summary {
  color: var(--soy-text-muted);
  font-size: 12px;
}

.review-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.leave-range {
  margin: 0;
  color: var(--soy-text-secondary);
  font-size: 13px;
}

.empty-state {
  padding: 34px 0;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}

@media (max-width: 700px) {
  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .toolbar__select {
    width: 100%;
  }

  .pagination-wrap {
    justify-content: center;
    overflow-x: auto;
  }
}
</style>

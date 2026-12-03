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
import { fetchCertificates, reviewCertificate } from '@/service/api/checkin';
import type { CertificateRecord, ReviewStatus } from '@/service/api/checkin';
import { formatDateTimeText } from '@/utils/date';

defineOptions({
  name: 'CheckinCertificatesPage'
});

const statusOptions: SelectOption[] = [
  { label: '待审核', value: 'pending' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' }
];

const loading = ref(false);
const list = ref<CertificateRecord[]>([]);
const total = ref(0);
const reviewingId = ref<number | null>(null);
const rejectVisible = ref(false);
const rejectLoading = ref(false);
const rejectTarget = ref<CertificateRecord | null>(null);

const filters = reactive<{
  status: ReviewStatus | null;
}>({
  status: 'pending'
});

const pagination = reactive({
  page: 1,
  pageSize: 10
});

async function loadCertificates(): Promise<void> {
  loading.value = true;
  try {
    const result = await fetchCertificates({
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
  void loadCertificates();
}

function changePage(page: number): void {
  pagination.page = page;
  void loadCertificates();
}

function changePageSize(pageSize: number): void {
  pagination.pageSize = pageSize;
  pagination.page = 1;
  void loadCertificates();
}

async function review(
  item: CertificateRecord,
  status: 'approved' | 'rejected',
  reason?: string
): Promise<void> {
  if (reviewingId.value !== null) return;
  reviewingId.value = item.id;
  try {
    await reviewCertificate(item.id, {
      status,
      rejectReason: status === 'rejected' ? reason : undefined
    });
    window.$message?.success(status === 'approved' ? '证书已通过' : '证书已驳回');
    rejectVisible.value = false;
    rejectTarget.value = null;
    await loadCertificates();
  } catch {
    // 请求层已统一提示
  } finally {
    reviewingId.value = null;
  }
}

function approve(item: CertificateRecord): void {
  void review(item, 'approved');
}

function openReject(item: CertificateRecord): void {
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

onMounted(loadCertificates);
</script>

<template>
  <div class="certificates-page">
    <PageHeader
      title="证书审核"
      description="审核员工提交的从业证书，驳回时请填写具体原因。"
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
        <span class="toolbar__summary">共 {{ total }} 条证书记录</span>
      </div>

      <NSpin :show="loading">
        <div v-if="list.length" class="review-list">
          <ReviewItem
            v-for="item in list"
            :key="item.id"
            :title="item.certificateName"
            :subtitle="item.userName || '未知员工'"
            :status="item.status"
            :time="formatDateTimeText(item.createdAt)"
            :images="item.imageUrls"
            :reject-reason="item.rejectReason"
          >
            <div class="certificate-meta">
              <span>发证机构：{{ item.issuer || '未填写' }}</span>
              <span>发证日期：{{ item.issuedDate || '未填写' }}</span>
            </div>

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
          <NEmpty description="暂无证书审核记录" class="empty-state" />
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
      title="驳回证书"
      :loading="rejectLoading"
      @confirm="submitReject"
    />
  </div>
</template>

<style scoped>
.certificates-page {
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

.certificate-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
  color: var(--soy-text-muted);
  font-size: 12px;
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

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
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
import { fetchWishList, updateWishStatus } from '@/service/api/canteen';
import type { Wish, WishStatus } from '@/service/api/canteen';
import { formatDateTimeText } from '@/utils/date';

defineOptions({
  name: 'CanteenWishesPage'
});

const STATUS_META: Record<
  WishStatus,
  { label: string; type: 'warning' | 'info' | 'success' | 'error' }
> = {
  pending: { label: '待查看', type: 'warning' },
  read: { label: '已查看', type: 'info' },
  adopted: { label: '已采纳', type: 'success' },
  rejected: { label: '未采纳', type: 'error' }
};

const statusOptions: SelectOption[] = [
  { label: '待查看', value: 'pending' },
  { label: '已查看', value: 'read' },
  { label: '已采纳', value: 'adopted' },
  { label: '未采纳', value: 'rejected' }
];

const loading = ref(false);
const list = ref<Wish[]>([]);
const total = ref(0);
const updatingId = ref<number | null>(null);

const filters = reactive<{
  status: WishStatus | null;
  keyword: string;
}>({
  status: null,
  keyword: ''
});

const pagination = reactive({
  page: 1,
  pageSize: 10
});

async function loadWishes(): Promise<void> {
  loading.value = true;
  try {
    const result = await fetchWishList({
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
  void loadWishes();
}

function handleReset(): void {
  filters.status = null;
  filters.keyword = '';
  handleSearch();
}

function handleStatusFilter(): void {
  pagination.page = 1;
  void loadWishes();
}

async function changeStatus(item: Wish, status: WishStatus): Promise<void> {
  if (updatingId.value !== null) return;
  updatingId.value = item.id;
  try {
    await updateWishStatus(item.id, status);
    window.$message?.success(
      status === 'read' ? '心愿已标记为已查看' : status === 'adopted' ? '心愿已采纳' : '心愿已标记为未采纳'
    );
    await loadWishes();
  } catch {
    // 请求层已统一提示
  } finally {
    updatingId.value = null;
  }
}

/** 采纳/不采纳为终态，操作前二次确认。 */
function requestChangeStatus(item: Wish, status: WishStatus): void {
  if (status !== 'adopted' && status !== 'rejected') {
    void changeStatus(item, status);
    return;
  }

  window.$dialog?.warning({
    title: status === 'adopted' ? '采纳心愿' : '不采纳心愿',
    content:
      status === 'adopted'
        ? `确定采纳「${item.dishName}」吗？采纳后状态不可回退。`
        : `确定将「${item.dishName}」标记为未采纳吗？该状态不可回退。`,
    positiveText: '确认',
    negativeText: '取消',
    onPositiveClick: () => changeStatus(item, status)
  });
}

function pageChange(page: number): void {
  pagination.page = page;
  void loadWishes();
}

function pageSizeChange(pageSize: number): void {
  pagination.pageSize = pageSize;
  pagination.page = 1;
  void loadWishes();
}

onMounted(loadWishes);
</script>

<template>
  <div class="wishes-page">
    <PageHeader
      title="心愿菜单"
      description="查看员工想吃的菜品并标记采纳，采纳结果会同步到员工端。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <div class="toolbar">
        <NInput
          v-model:value="filters.keyword"
          clearable
          placeholder="搜索菜名、理由或员工"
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
    </NCard>

    <NSpin :show="loading">
      <div v-if="list.length" class="wish-list">
        <article v-for="item in list" :key="item.id" class="wish-card card-wrapper">
          <div class="wish-card__head">
            <div class="wish-card__title">
              <span class="wish-card__icon">
                <AppIcon name="heart" :size="16" />
              </span>
              <h3>{{ item.dishName }}</h3>
            </div>
            <NTag size="small" :bordered="false" :type="STATUS_META[item.status].type">
              {{ STATUS_META[item.status].label }}
            </NTag>
          </div>

          <p class="wish-card__reason">{{ item.reason || '未填写理由' }}</p>

          <div class="wish-card__footer">
            <div class="wish-card__meta">
              <span>提交人：{{ item.userName }}</span>
              <span>{{ formatDateTimeText(item.createdAt) }}</span>
            </div>

            <div class="wish-card__actions">
              <NButton
                v-if="item.status === 'pending'"
                size="small"
                secondary
                :loading="updatingId === item.id"
                @click="requestChangeStatus(item, 'read')"
              >
                标记已查看
              </NButton>
              <NButton
                v-if="item.status === 'pending' || item.status === 'read'"
                size="small"
                type="primary"
                secondary
                :loading="updatingId === item.id"
                @click="requestChangeStatus(item, 'adopted')"
              >
                采纳
              </NButton>
              <NButton
                v-if="item.status === 'pending' || item.status === 'read'"
                size="small"
                quaternary
                :loading="updatingId === item.id"
                @click="requestChangeStatus(item, 'rejected')"
              >
                不采纳
              </NButton>
            </div>
          </div>
        </article>
      </div>

      <NCard v-else :bordered="false" class="card-wrapper">
        <NEmpty description="暂无心愿菜单" class="empty-state" />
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
.wishes-page {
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
  width: 280px;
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

.wish-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.wish-card {
  padding: 16px 18px;
  border-radius: 6px;
  background: #fff;
}

.wish-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.wish-card__title {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 8px;
}

.wish-card__icon {
  display: inline-flex;
  width: 28px;
  height: 28px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #fff0f6;
  color: #eb2f96;
}

.wish-card__title h3 {
  margin: 0;
  overflow: hidden;
  color: var(--soy-text);
  font-size: 15px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wish-card__reason {
  min-height: 44px;
  margin: 12px 0 14px;
  color: var(--soy-text-secondary);
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.wish-card__footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--soy-border);
}

.wish-card__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.wish-card__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.empty-state {
  padding: 34px 0;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
}

@media (max-width: 1100px) {
  .wish-list {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .toolbar__search,
  .toolbar__select {
    width: 100%;
  }

  .toolbar__count {
    text-align: left;
  }

  .pagination-wrap {
    justify-content: center;
    overflow-x: auto;
  }
}
</style>

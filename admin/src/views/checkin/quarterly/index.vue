<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NDatePicker,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NInputNumber,
  NModal,
  NPagination,
  NSelect,
  NSpin,
  NTabPane,
  NTabs,
  NTag
} from 'naive-ui';
import type { FormInst, FormRules, SelectOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import ReviewItem from '@/components/review-item/index.vue';
import ReviewRejectModal from '@/components/review-reject-modal/index.vue';
import { fetchDepartments } from '@/service/api/employee';
import {
  createQuarterlyTask,
  deleteQuarterlyTask,
  fetchQuarterlyTasks,
  fetchTaskCheckins,
  reviewTaskCheckin,
  updateQuarterlyTask
} from '@/service/api/checkin';
import type {
  QuarterlyTask,
  QuarterlyTaskType,
  ReviewStatus,
  TaskCheckin
} from '@/service/api/checkin';
import type { Department } from '@/types/auth';
import { formatDateTimeText, parseDate, toDateString } from '@/utils/date';

defineOptions({
  name: 'CheckinQuarterlyPage'
});

const TASK_TYPE_LABELS: Record<QuarterlyTaskType, string> = {
  location: '地点打卡',
  sport: '运动打卡',
  art: '德艺打卡'
};

const TASK_TYPE_COLORS: Record<QuarterlyTaskType, 'info' | 'success' | 'warning'> = {
  location: 'info',
  sport: 'success',
  art: 'warning'
};

const taskTypeOptions: SelectOption[] = [
  { label: '地点打卡', value: 'location' },
  { label: '运动打卡', value: 'sport' },
  { label: '德艺打卡', value: 'art' }
];

const statusOptions: SelectOption[] = [
  { label: '待审核', value: 'pending' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' }
];

const tab = ref<'tasks' | 'checkins'>('tasks');
const departments = ref<Department[]>([]);
const departmentOptions = computed<SelectOption[]>(() =>
  departments.value.map((item) => ({ label: item.name, value: item.id }))
);
const departmentNameMap = computed(
  () => new Map(departments.value.map((item) => [item.id, item.name]))
);

function monthToTimestamp(value: string): number {
  const [year = 1970, month = 1] = value.split('-').map(Number);
  return new Date(year, month - 1, 1).getTime();
}

function timestampToMonth(value: number): string {
  const date = new Date(value);
  return `${date.getFullYear()}-${`${date.getMonth() + 1}`.padStart(2, '0')}`;
}

function currentMonthRange(): [number, number] {
  const now = new Date();
  return [
    new Date(now.getFullYear(), now.getMonth(), 1).getTime(),
    new Date(now.getFullYear(), now.getMonth() + 1, 0).getTime()
  ];
}

/* ===== 季度任务 ===== */

const taskLoading = ref(false);
const tasks = ref<QuarterlyTask[]>([]);
const taskModalVisible = ref(false);
const taskModalMode = ref<'create' | 'edit'>('create');
const taskSaving = ref(false);
const taskFormRef = ref<FormInst | null>(null);
const editingTaskId = ref<number | null>(null);

const taskForm = reactive<{
  title: string;
  taskType: QuarterlyTaskType;
  month: number | null;
  description: string;
  targetValue: number | null;
  dateRange: [number, number] | null;
  departmentIds: number[];
}>({
  title: '',
  taskType: 'location',
  month: null,
  description: '',
  targetValue: null,
  dateRange: null,
  departmentIds: []
});

const taskRules: FormRules = {
  title: [
    { required: true, message: '请输入任务标题', trigger: ['input', 'blur'] },
    { max: 100, message: '标题不能超过 100 个字', trigger: 'blur' }
  ],
  taskType: [{ required: true, message: '请选择任务类型', trigger: 'change' }],
  month: [{ required: true, type: 'number', message: '请选择发布月份', trigger: 'change' }],
  dateRange: [{ required: true, type: 'array', message: '请选择任务日期', trigger: 'change' }]
};

async function loadTasks(): Promise<void> {
  taskLoading.value = true;
  try {
    tasks.value = await fetchQuarterlyTasks();
  } catch {
    // 请求层已统一提示
  } finally {
    taskLoading.value = false;
  }
}

async function loadDepartments(): Promise<void> {
  try {
    departments.value = await fetchDepartments();
  } catch {
    // 请求层已统一提示
  }
}

function departmentText(task: QuarterlyTask): string {
  if (!task.departmentIds.length) return '全部部门';
  return task.departmentIds
    .map((id) => departmentNameMap.value.get(id) || `部门 #${id}`)
    .join('、');
}

async function openTaskModal(mode: 'create' | 'edit', task?: QuarterlyTask): Promise<void> {
  taskModalMode.value = mode;
  editingTaskId.value = task?.id ?? null;
  const [defaultStart, defaultEnd] = currentMonthRange();
  taskForm.title = task?.title ?? '';
  taskForm.taskType = task?.taskType ?? 'location';
  taskForm.month = task ? monthToTimestamp(task.month) : defaultStart;
  taskForm.description = task?.description ?? '';
  taskForm.targetValue = task?.targetValue ?? null;
  taskForm.dateRange = task
    ? [parseDate(task.startDate).getTime(), parseDate(task.endDate).getTime()]
    : [defaultStart, defaultEnd];
  taskForm.departmentIds = task ? [...task.departmentIds] : [];
  taskModalVisible.value = true;
  await nextTick();
  taskFormRef.value?.restoreValidation();
}

async function submitTask(): Promise<void> {
  if (taskSaving.value) return;

  try {
    await taskFormRef.value?.validate();
  } catch {
    return;
  }

  if (!taskForm.dateRange || taskForm.month === null) return;
  const [start, end] = taskForm.dateRange;
  if (end < start) {
    window.$message?.warning('结束日期不能早于开始日期');
    return;
  }

  const payload = {
    title: taskForm.title.trim(),
    taskType: taskForm.taskType,
    month: timestampToMonth(taskForm.month),
    description: taskForm.description.trim() || null,
    targetValue: taskForm.targetValue,
    startDate: toDateString(new Date(start)),
    endDate: toDateString(new Date(end)),
    departmentIds: taskForm.departmentIds ?? []
  };

  taskSaving.value = true;
  try {
    if (taskModalMode.value === 'create') {
      await createQuarterlyTask(payload);
      window.$message?.success('季度任务已发布');
    } else if (editingTaskId.value !== null) {
      await updateQuarterlyTask(editingTaskId.value, payload);
      window.$message?.success('季度任务已更新');
    }
    taskModalVisible.value = false;
    await loadTasks();
  } catch {
    // 请求层已统一提示，保留弹窗供修正
  } finally {
    taskSaving.value = false;
  }
}

function removeTask(task: QuarterlyTask): void {
  window.$dialog?.warning({
    title: '删除季度任务',
    content: `确定删除「${task.title}」吗？删除后员工端不再显示该任务。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await deleteQuarterlyTask(task.id);
        window.$message?.success('季度任务已删除');
        await loadTasks();
      } catch {
        // 请求层已统一提示
      }
    }
  });
}

/* ===== 任务打卡审核 ===== */

const checkinLoading = ref(false);
const checkins = ref<TaskCheckin[]>([]);
const checkinTotal = ref(0);
const reviewingId = ref<number | null>(null);
const rejectVisible = ref(false);
const rejectLoading = ref(false);
const rejectTarget = ref<TaskCheckin | null>(null);

const checkinFilters = reactive<{
  status: ReviewStatus | null;
}>({
  status: 'pending'
});

const checkinPagination = reactive({
  page: 1,
  pageSize: 10
});

async function loadCheckins(): Promise<void> {
  checkinLoading.value = true;
  try {
    const result = await fetchTaskCheckins({
      status: checkinFilters.status ?? undefined,
      page: checkinPagination.page,
      pageSize: checkinPagination.pageSize
    });
    checkins.value = result.list;
    checkinTotal.value = result.total;
  } catch {
    // 请求层已统一提示
  } finally {
    checkinLoading.value = false;
  }
}

function handleCheckinStatus(value: ReviewStatus | null): void {
  checkinFilters.status = value;
  checkinPagination.page = 1;
  void loadCheckins();
}

function changeCheckinPage(page: number): void {
  checkinPagination.page = page;
  void loadCheckins();
}

function changeCheckinPageSize(pageSize: number): void {
  checkinPagination.pageSize = pageSize;
  checkinPagination.page = 1;
  void loadCheckins();
}

async function review(
  item: TaskCheckin,
  status: 'approved' | 'rejected',
  reason?: string
): Promise<void> {
  if (reviewingId.value !== null) return;
  reviewingId.value = item.id;
  try {
    await reviewTaskCheckin(item.id, {
      status,
      rejectReason: status === 'rejected' ? reason : undefined
    });
    window.$message?.success(status === 'approved' ? '任务打卡已通过' : '任务打卡已驳回');
    rejectVisible.value = false;
    rejectTarget.value = null;
    await loadCheckins();
  } catch {
    // 请求层已统一提示
  } finally {
    reviewingId.value = null;
  }
}

function approve(item: TaskCheckin): void {
  void review(item, 'approved');
}

function openReject(item: TaskCheckin): void {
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

onMounted(() => {
  void loadDepartments();
  void loadTasks();
  void loadCheckins();
});
</script>

<template>
  <div class="quarterly-page">
    <PageHeader
      title="季度任务"
      description="按月发布地点、运动、德艺任务，并审核员工提交的任务打卡。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <NTabs v-model:value="tab" type="line" animated>
        <NTabPane name="tasks" tab="季度任务">
          <div class="toolbar">
            <div class="toolbar__summary">
              共 <strong>{{ tasks.length }}</strong> 个进行中的任务
            </div>
            <NButton type="primary" @click="openTaskModal('create')">
              <template #icon>
                <AppIcon name="plus" :size="15" />
              </template>
              发布任务
            </NButton>
          </div>

          <NSpin :show="taskLoading">
            <div v-if="tasks.length" class="task-grid">
              <article v-for="task in tasks" :key="task.id" class="task-card">
                <header class="task-card__head">
                  <div class="task-card__title">
                    <span class="task-card__icon">
                      <AppIcon name="calendar" :size="16" />
                    </span>
                    <strong>{{ task.title }}</strong>
                    <NTag size="small" :bordered="false" :type="TASK_TYPE_COLORS[task.taskType]">
                      {{ TASK_TYPE_LABELS[task.taskType] }}
                    </NTag>
                  </div>
                  <div class="task-card__actions">
                    <NButton size="tiny" secondary @click="openTaskModal('edit', task)">编辑</NButton>
                    <NButton size="tiny" quaternary type="error" @click="removeTask(task)">删除</NButton>
                  </div>
                </header>

                <p v-if="task.description" class="task-card__description">{{ task.description }}</p>

                <div class="task-card__meta">
                  <span>
                    <AppIcon name="calendar" :size="13" />
                    {{ task.month }} · {{ task.startDate }} 至 {{ task.endDate }}
                  </span>
                  <span>
                    <AppIcon name="stats" :size="13" />
                    目标 {{ task.targetValue ?? '不限' }}
                  </span>
                  <span>
                    <AppIcon name="users" :size="13" />
                    {{ departmentText(task) }}
                  </span>
                </div>
              </article>
            </div>

            <NCard v-else :bordered="false">
              <NEmpty description="暂无季度任务" class="empty-state" />
            </NCard>
          </NSpin>
        </NTabPane>

        <NTabPane name="checkins" tab="打卡审核">
          <div class="toolbar">
            <NSelect
              v-model:value="checkinFilters.status"
              :options="statusOptions"
              clearable
              placeholder="全部状态"
              class="toolbar__select"
              @update:value="handleCheckinStatus"
            />
            <span class="toolbar__summary">共 {{ checkinTotal }} 条打卡记录</span>
          </div>

          <NSpin :show="checkinLoading">
            <div v-if="checkins.length" class="review-list">
              <ReviewItem
                v-for="item in checkins"
                :key="item.id"
                :title="item.userName || '未知员工'"
                :subtitle="`${TASK_TYPE_LABELS[item.taskType] || '任务打卡'} · ${item.taskTitle}`"
                :status="item.status"
                :time="formatDateTimeText(item.createdAt)"
                :images="item.imageUrls"
                :reject-reason="item.rejectReason"
              >
                <p class="checkin-remark">{{ item.remark || '未填写备注' }}</p>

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
              <NEmpty description="暂无任务打卡记录" class="empty-state" />
            </NCard>
          </NSpin>

          <div v-if="checkinTotal > 0" class="pagination-wrap">
            <NPagination
              :page="checkinPagination.page"
              :page-size="checkinPagination.pageSize"
              :item-count="checkinTotal"
              :page-sizes="[10, 20, 50]"
              show-size-picker
              @update:page="changeCheckinPage"
              @update:page-size="changeCheckinPageSize"
            />
          </div>
        </NTabPane>
      </NTabs>
    </NCard>

    <NModal
      v-model:show="taskModalVisible"
      preset="card"
      :title="taskModalMode === 'create' ? '发布季度任务' : '编辑季度任务'"
      :style="{ width: '600px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!taskSaving"
    >
      <NForm ref="taskFormRef" :model="taskForm" :rules="taskRules" label-placement="top">
        <NFormItem label="任务标题" path="title">
          <NInput v-model:value="taskForm.title" maxlength="100" placeholder="如：打卡城市公园" />
        </NFormItem>

        <div class="form-grid">
          <NFormItem label="任务类型" path="taskType">
            <NSelect v-model:value="taskForm.taskType" :options="taskTypeOptions" class="full-width" />
          </NFormItem>

          <NFormItem label="发布月份" path="month">
            <NDatePicker
              v-model:value="taskForm.month"
              type="month"
              clearable
              class="full-width"
            />
          </NFormItem>
        </div>

        <NFormItem label="任务说明" path="description">
          <NInput
            v-model:value="taskForm.description"
            type="textarea"
            maxlength="500"
            show-count
            :autosize="{ minRows: 2, maxRows: 4 }"
            placeholder="说明打卡要求，如景点名称、步数要求等"
          />
        </NFormItem>

        <NFormItem label="任务日期" path="dateRange">
          <NDatePicker
            v-model:value="taskForm.dateRange"
            type="daterange"
            clearable
            class="full-width"
          />
        </NFormItem>

        <div class="form-grid">
          <NFormItem label="目标值" path="targetValue">
            <NInputNumber
              v-model:value="taskForm.targetValue"
              :min="1"
              :max="999999"
              clearable
              placeholder="选填，如 20000 步"
              class="full-width"
            />
          </NFormItem>

          <NFormItem label="发布部门" path="departmentIds">
            <NSelect
              v-model:value="taskForm.departmentIds"
              :options="departmentOptions"
              multiple
              clearable
              placeholder="不选表示全部部门"
              class="full-width"
            />
          </NFormItem>
        </div>

        <p class="form-tip">不选择部门时，任务对全部员工可见。</p>
      </NForm>

      <template #footer>
        <div class="modal-footer">
          <NButton :disabled="taskSaving" @click="taskModalVisible = false">取消</NButton>
          <NButton type="primary" :loading="taskSaving" @click="submitTask">保存</NButton>
        </div>
      </template>
    </NModal>

    <ReviewRejectModal
      v-model:show="rejectVisible"
      title="驳回任务打卡"
      :loading="rejectLoading"
      @confirm="submitReject"
    />
  </div>
</template>

<style scoped>
.quarterly-page {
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

.toolbar__summary {
  color: var(--soy-text-muted);
  font-size: 12px;
}

.toolbar__summary strong {
  color: var(--soy-primary);
  font-size: 13px;
}

.toolbar__select {
  width: 150px;
}

.task-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.task-card {
  padding: 15px 16px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fff;
}

.task-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.task-card__title {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 8px;
}

.task-card__icon {
  display: inline-flex;
  width: 30px;
  height: 30px;
  flex: none;
  align-items: center;
  justify-content: center;
  border-radius: 7px;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

.task-card__title strong {
  overflow: hidden;
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-card__actions {
  display: flex;
  flex: none;
  gap: 4px;
}

.task-card__description {
  display: -webkit-box;
  margin: 10px 0 0;
  overflow: hidden;
  color: var(--soy-text-secondary);
  font-size: 12.5px;
  line-height: 1.7;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.task-card__meta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 10px;
  color: var(--soy-text-muted);
  font-size: 12px;
}

.task-card__meta span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.review-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.checkin-remark {
  margin: 0;
  color: var(--soy-text-secondary);
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.empty-state {
  padding: 34px 0;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 16px;
}

.full-width {
  width: 100%;
}

.form-tip {
  margin: 0;
  color: var(--soy-text-muted);
  font-size: 12px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 1000px) {
  .task-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .toolbar__select {
    width: 100%;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .pagination-wrap {
    justify-content: center;
    overflow-x: auto;
  }

  .modal-footer :deep(.n-button) {
    flex: 1;
  }
}
</style>

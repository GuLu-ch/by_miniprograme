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
  createExerciseTask,
  deleteExerciseTask,
  fetchExerciseCheckins,
  fetchExerciseTasks,
  reviewExerciseCheckin,
  updateExerciseTask
} from '@/service/api/checkin';
import type { ExerciseCheckin, ExerciseTask, ReviewStatus } from '@/service/api/checkin';
import type { Department } from '@/types/auth';
import {
  addDays,
  currentMonday,
  formatDateTimeText,
  parseDate,
  toDateString
} from '@/utils/date';

defineOptions({
  name: 'CheckinExercisePage'
});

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

/* ===== 运动任务 ===== */

const taskLoading = ref(false);
const tasks = ref<ExerciseTask[]>([]);
const taskModalVisible = ref(false);
const taskModalMode = ref<'create' | 'edit'>('create');
const taskSaving = ref(false);
const taskFormRef = ref<FormInst | null>(null);
const editingTaskId = ref<number | null>(null);

const taskForm = reactive<{
  title: string;
  dateRange: [number, number] | null;
  targetValue: number | null;
  departmentIds: number[];
}>({
  title: '',
  dateRange: null,
  targetValue: null,
  departmentIds: []
});

const taskRules: FormRules = {
  title: [
    { required: true, message: '请输入任务标题', trigger: ['input', 'blur'] },
    { max: 100, message: '标题不能超过 100 个字', trigger: 'blur' }
  ],
  dateRange: [{ required: true, type: 'array', message: '请选择任务日期', trigger: 'change' }]
};

async function loadTasks(): Promise<void> {
  taskLoading.value = true;
  try {
    tasks.value = await fetchExerciseTasks();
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

function departmentText(task: ExerciseTask): string {
  if (!task.departmentIds.length) return '全部部门';
  return task.departmentIds
    .map((id) => departmentNameMap.value.get(id) || `部门 #${id}`)
    .join('、');
}

async function openTaskModal(mode: 'create' | 'edit', task?: ExerciseTask): Promise<void> {
  taskModalMode.value = mode;
  editingTaskId.value = task?.id ?? null;
  const defaultStart = currentMonday();
  taskForm.title = task?.title ?? '';
  taskForm.dateRange = task
    ? [parseDate(task.startDate).getTime(), parseDate(task.endDate).getTime()]
    : [parseDate(defaultStart).getTime(), parseDate(addDays(defaultStart, 4)).getTime()];
  taskForm.targetValue = task?.targetValue ?? null;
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

  if (!taskForm.dateRange) return;
  const [start, end] = taskForm.dateRange;
  if (end < start) {
    window.$message?.warning('结束日期不能早于开始日期');
    return;
  }

  const payload = {
    title: taskForm.title.trim(),
    startDate: toDateString(new Date(start)),
    endDate: toDateString(new Date(end)),
    targetValue: taskForm.targetValue,
    departmentIds: taskForm.departmentIds ?? []
  };

  taskSaving.value = true;
  try {
    if (taskModalMode.value === 'create') {
      await createExerciseTask(payload);
      window.$message?.success('运动任务已发布');
    } else if (editingTaskId.value !== null) {
      await updateExerciseTask(editingTaskId.value, payload);
      window.$message?.success('运动任务已更新');
    }
    taskModalVisible.value = false;
    await loadTasks();
  } catch {
    // 请求层已统一提示，保留弹窗供修正
  } finally {
    taskSaving.value = false;
  }
}

function removeTask(task: ExerciseTask): void {
  window.$dialog?.warning({
    title: '删除运动任务',
    content: `确定删除「${task.title}」吗？删除后员工端不再显示该任务。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await deleteExerciseTask(task.id);
        window.$message?.success('运动任务已删除');
        await loadTasks();
      } catch {
        // 请求层已统一提示
      }
    }
  });
}

/* ===== 打卡审核 ===== */

const checkinLoading = ref(false);
const checkins = ref<ExerciseCheckin[]>([]);
const checkinTotal = ref(0);
const reviewingId = ref<number | null>(null);
const rejectVisible = ref(false);
const rejectLoading = ref(false);
const rejectTarget = ref<ExerciseCheckin | null>(null);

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
    const result = await fetchExerciseCheckins({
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

function timeRange(item: ExerciseCheckin): string {
  return `${item.startHour}:00 – ${item.endHour}:00`;
}

async function review(
  item: ExerciseCheckin,
  status: 'approved' | 'rejected',
  reason?: string
): Promise<void> {
  if (reviewingId.value !== null) return;
  reviewingId.value = item.id;
  try {
    await reviewExerciseCheckin(item.id, {
      status,
      rejectReason: status === 'rejected' ? reason : undefined
    });
    window.$message?.success(status === 'approved' ? '打卡已通过' : '打卡已驳回');
    rejectVisible.value = false;
    rejectTarget.value = null;
    await loadCheckins();
  } catch {
    // 请求层已统一提示
  } finally {
    reviewingId.value = null;
  }
}

function approve(item: ExerciseCheckin): void {
  void review(item, 'approved');
}

function openReject(item: ExerciseCheckin): void {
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
  <div class="exercise-page">
    <PageHeader
      title="运动打卡"
      description="按周发布运动任务，并审核员工提交的运动打卡记录。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <NTabs v-model:value="tab" type="line" animated>
        <NTabPane name="tasks" tab="运动任务">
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
                  </div>
                  <div class="task-card__actions">
                    <NButton size="tiny" secondary @click="openTaskModal('edit', task)">编辑</NButton>
                    <NButton size="tiny" quaternary type="error" @click="removeTask(task)">删除</NButton>
                  </div>
                </header>

                <div class="task-card__meta">
                  <span>
                    <AppIcon name="calendar" :size="13" />
                    {{ task.startDate }} 至 {{ task.endDate }}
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
              <NEmpty description="暂无运动任务" class="empty-state" />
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
                :subtitle="`${item.sportType} · ${item.checkinDate} ${timeRange(item)}`"
                :status="item.status"
                :time="formatDateTimeText(item.createdAt)"
                :images="item.imageUrls"
                :reject-reason="item.rejectReason"
              >
                <div class="checkin-detail">
                  <NTag v-if="item.taskTitle" size="small" :bordered="false" type="info">
                    {{ item.taskTitle }}
                  </NTag>
                  <NTag v-else size="small" :bordered="false">自由打卡</NTag>
                  <span v-if="item.calories">卡路里 {{ item.calories }} kcal</span>
                  <span v-if="item.distanceKm">里程 {{ item.distanceKm }} km</span>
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
              <NEmpty description="暂无打卡记录" class="empty-state" />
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
      :title="taskModalMode === 'create' ? '发布运动任务' : '编辑运动任务'"
      :style="{ width: '560px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!taskSaving"
    >
      <NForm ref="taskFormRef" :model="taskForm" :rules="taskRules" label-placement="top">
        <NFormItem label="任务标题" path="title">
          <NInput v-model:value="taskForm.title" maxlength="100" placeholder="如：每周运动打卡" />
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
          <NFormItem label="目标次数" path="targetValue">
            <NInputNumber
              v-model:value="taskForm.targetValue"
              :min="1"
              :max="999"
              clearable
              placeholder="选填"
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
      title="驳回运动打卡"
      :loading="rejectLoading"
      @confirm="submitReject"
    />
  </div>
</template>

<style scoped>
.exercise-page {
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

.task-card__meta {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 12px;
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

.checkin-detail {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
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

<script setup lang="ts">
import { computed, h, nextTick, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NDataTable,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NModal,
  NSpin,
  NTag
} from 'naive-ui';
import type { DataTableColumns, FormInst, FormRules } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { useMobile } from '@/hooks/use-mobile';
import {
  createDepartment,
  deleteDepartment,
  fetchDepartments,
  updateDepartment
} from '@/service/api/employee';
import type { Department } from '@/types/auth';

defineOptions({
  name: 'DepartmentsPage'
});

const isMobile = useMobile();
const loading = ref(false);
const departments = ref<Department[]>([]);
const keyword = ref('');

const filteredDepartments = computed(() => {
  const text = keyword.value.trim();
  if (!text) return departments.value;
  return departments.value.filter((item) => item.name.includes(text));
});

/** 加载全部部门。 */
async function loadDepartments(): Promise<void> {
  loading.value = true;
  try {
    departments.value = await fetchDepartments();
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

/** 新增 / 编辑部门 */
const modalVisible = ref(false);
const modalMode = ref<'create' | 'edit'>('create');
const modalSaving = ref(false);
const formRef = ref<FormInst | null>(null);
const editingId = ref<number | null>(null);
const formModel = reactive({
  name: ''
});

const rules: FormRules = {
  name: [
    { required: true, message: '请输入部门名称', trigger: ['input', 'blur'] },
    { max: 50, message: '部门名称不能超过 50 个字符', trigger: 'blur' }
  ]
};

async function openModal(mode: 'create' | 'edit', department?: Department): Promise<void> {
  modalMode.value = mode;
  editingId.value = department?.id ?? null;
  formModel.name = department?.name ?? '';
  modalVisible.value = true;
  await nextTick();
  formRef.value?.restoreValidation();
}

async function submitDepartment(): Promise<void> {
  if (modalSaving.value) return;

  try {
    await formRef.value?.validate();
  } catch {
    return;
  }

  modalSaving.value = true;
  try {
    if (modalMode.value === 'create') {
      await createDepartment(formModel.name.trim());
      window.$message?.success('部门已新增');
    } else if (editingId.value !== null) {
      await updateDepartment(editingId.value, formModel.name.trim());
      window.$message?.success('部门名称已更新');
    }
    modalVisible.value = false;
    await loadDepartments();
  } catch {
    // 请求层已统一提示，保持弹窗供用户修正
  } finally {
    modalSaving.value = false;
  }
}

/** 删除部门前二次确认。 */
function removeDepartment(department: Department): void {
  window.$dialog?.warning({
    title: '删除部门',
    content: `确定删除「${department.name}」吗？有成员或任务引用时将无法删除。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await deleteDepartment(department.id);
        window.$message?.success('部门已删除');
        await loadDepartments();
      } catch {
        // 请求层已统一提示
      }
    }
  });
}

const columns: DataTableColumns<Department> = [
  {
    title: '部门名称',
    key: 'name',
    minWidth: 220,
    render: (row) =>
      h('div', { class: 'department-cell' }, [
        h('span', { class: 'department-cell__icon' }, row.name.slice(0, 1)),
        h('span', { class: 'department-cell__name' }, row.name)
      ])
  },
  {
    title: '操作',
    key: 'actions',
    width: 150,
    render: (row) =>
      h(
        'div',
        { class: 'row-actions' },
        [
          h(
            NButton,
            {
              size: 'small',
              quaternary: true,
              type: 'primary',
              onClick: () => void openModal('edit', row)
            },
            { default: () => '编辑' }
          ),
          h(
            NButton,
            {
              size: 'small',
              quaternary: true,
              type: 'error',
              onClick: () => removeDepartment(row)
            },
            { default: () => '删除' }
          )
        ]
      )
  }
];

onMounted(loadDepartments);
</script>

<template>
  <div class="departments-page">
    <PageHeader title="部门管理" description="维护组织架构；部门被员工或任务引用时不能删除。">
      <template #actions>
        <NButton type="primary" @click="openModal('create')">
          <template #icon>
            <AppIcon name="plus" :size="15" />
          </template>
          新增部门
        </NButton>
      </template>
    </PageHeader>

    <NCard :bordered="false" class="department-card card-wrapper">
      <template #header>
        <div class="department-card__header">
          <div>
            <strong>部门列表</strong>
            <NTag size="small" :bordered="false">{{ departments.length }} 个</NTag>
          </div>
          <NInput
            v-model:value="keyword"
            clearable
            placeholder="搜索部门"
            class="department-search"
          >
            <template #prefix>
              <AppIcon name="search" :size="15" />
            </template>
          </NInput>
        </div>
      </template>

      <NDataTable
        v-if="!isMobile"
        :columns="columns"
        :data="filteredDepartments"
        :loading="loading"
        :row-key="(row: Department) => row.id"
        :bordered="false"
      />

      <NSpin v-else :show="loading">
        <div v-if="filteredDepartments.length" class="department-cards">
          <article
            v-for="department in filteredDepartments"
            :key="department.id"
            class="department-mobile-card"
          >
            <div class="department-mobile-card__identity">
              <span class="department-cell__icon">{{ department.name.slice(0, 1) }}</span>
              <strong>{{ department.name }}</strong>
            </div>
            <div class="department-mobile-card__actions">
              <NButton size="small" secondary @click="openModal('edit', department)">编辑</NButton>
              <NButton size="small" quaternary type="error" @click="removeDepartment(department)">
                删除
              </NButton>
            </div>
          </article>
        </div>
        <NEmpty v-else description="暂无部门" class="empty-state" />
      </NSpin>
    </NCard>

    <NModal
      v-model:show="modalVisible"
      preset="card"
      :title="modalMode === 'create' ? '新增部门' : '编辑部门'"
      :style="{ width: '420px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!modalSaving"
    >
      <NForm ref="formRef" :model="formModel" :rules="rules" label-placement="top" :show-require-mark="false">
        <NFormItem label="部门名称" path="name">
          <NInput
            v-model:value="formModel.name"
            maxlength="50"
            placeholder="如：研发部"
            @keyup.enter="submitDepartment"
          />
        </NFormItem>
      </NForm>

      <template #footer>
        <div class="modal-footer">
          <NButton :disabled="modalSaving" @click="modalVisible = false">取消</NButton>
          <NButton type="primary" :loading="modalSaving" @click="submitDepartment">
            {{ modalMode === 'create' ? '创建部门' : '保存修改' }}
          </NButton>
        </div>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
.department-card {
  border-radius: 6px;
}

.department-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.department-card__header strong {
  margin-right: 8px;
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.department-search {
  width: 210px;
}

.department-cards {
  display: grid;
  gap: 10px;
}

.department-mobile-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 13px 14px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
}

.department-mobile-card__identity {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 10px;
}

.department-mobile-card__identity strong {
  overflow: hidden;
  color: var(--soy-text);
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.department-mobile-card__actions {
  display: flex;
  flex-shrink: 0;
  gap: 4px;
}

.empty-state {
  padding: 30px 0;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 9px;
}

:deep(.department-cell) {
  display: flex;
  align-items: center;
  gap: 10px;
}

:deep(.department-cell__icon) {
  display: inline-flex;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
  font-size: 12px;
  font-weight: 600;
}

:deep(.department-cell__name) {
  color: var(--soy-text);
  font-size: 13px;
  font-weight: 500;
}

:deep(.row-actions) {
  display: flex;
  align-items: center;
}

@media (max-width: 560px) {
  .department-card__header {
    align-items: stretch;
    flex-direction: column;
    gap: 10px;
  }

  .department-search {
    width: 100%;
  }
}
</style>

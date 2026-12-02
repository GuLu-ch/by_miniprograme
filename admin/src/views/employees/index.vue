<script setup lang="ts">
import { computed, h, nextTick, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NDataTable,
  NDropdown,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NModal,
  NPagination,
  NSelect,
  NSpace,
  NSpin,
  NTag
} from 'naive-ui';
import type {
  DataTableColumns,
  DropdownOption,
  FormInst,
  FormItemRule,
  FormRules,
  SelectOption
} from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { useMobile } from '@/hooks/use-mobile';
import {
  createEmployee,
  fetchDepartments,
  fetchEmployees,
  resetEmployeePassword,
  setEmployeeStatus,
  unbindEmployeeOpenid,
  updateEmployee
} from '@/service/api/employee';
import type { AdminUser } from '@/service/api/employee';
import { useAuthStore } from '@/store/modules/auth';
import type { Department, UserRole } from '@/types/auth';

defineOptions({
  name: 'EmployeesPage'
});

const ROLE_LABELS: Record<UserRole, string> = {
  admin: '管理员',
  chef: '厨师',
  staff: '员工'
};

const ROLE_COLORS: Record<UserRole, 'info' | 'warning' | 'default'> = {
  admin: 'info',
  chef: 'warning',
  staff: 'default'
};

const roleOptions: SelectOption[] = [
  { label: '员工', value: 'staff' },
  { label: '厨师', value: 'chef' },
  { label: '管理员', value: 'admin' }
];

const authStore = useAuthStore();
const isMobile = useMobile();

const loading = ref(false);
const users = ref<AdminUser[]>([]);
const total = ref(0);
const departments = ref<Department[]>([]);
let requestSeq = 0;

const filters = reactive<{
  keyword: string;
  departmentId: number | null;
  role: UserRole | null;
}>({
  keyword: '',
  departmentId: null,
  role: null
});

const pagination = reactive({
  page: 1,
  pageSize: 20
});

const departmentOptions = computed<SelectOption[]>(() =>
  departments.value.map((item) => ({ label: item.name, value: item.id }))
);

const isSelf = (user: AdminUser): boolean => user.id === authStore.userInfo?.id;

/** 加载员工列表。 */
async function loadEmployees(): Promise<void> {
  const seq = ++requestSeq;
  loading.value = true;
  try {
    const result = await fetchEmployees({
      keyword: filters.keyword.trim(),
      departmentId: filters.departmentId ?? undefined,
      role: filters.role ?? undefined,
      page: pagination.page,
      pageSize: pagination.pageSize
    });
    if (seq !== requestSeq) return;
    users.value = result.list;
    total.value = result.total;
  } catch {
    // 请求层已统一展示错误提示，保留当前列表数据
  } finally {
    if (seq === requestSeq) loading.value = false;
  }
}

/** 加载部门下拉选项。 */
async function loadDepartments(): Promise<void> {
  try {
    departments.value = await fetchDepartments();
  } catch {
    // 请求层已统一展示错误提示
  }
}

/** 查询与重置筛选。 */
function handleSearch(): void {
  pagination.page = 1;
  void loadEmployees();
}

function handleResetFilters(): void {
  filters.keyword = '';
  filters.departmentId = null;
  filters.role = null;
  handleSearch();
}

function handleDepartmentChange(value: number | null): void {
  filters.departmentId = value;
  handleSearch();
}

function handleRoleChange(value: UserRole | null): void {
  filters.role = value;
  handleSearch();
}

/** 新增 / 编辑弹窗 */
const modalVisible = ref(false);
const modalMode = ref<'create' | 'edit'>('create');
const modalSaving = ref(false);
const formRef = ref<FormInst | null>(null);
const editingId = ref<number | null>(null);
const editingSelf = ref(false);

const formModel = reactive<{
  name: string;
  phone: string;
  role: UserRole;
  password: string;
  departmentIds: number[];
}>({
  name: '',
  phone: '',
  role: 'staff',
  password: '',
  departmentIds: []
});

const formRules = computed<FormRules>(() => ({
  name: [
    { required: true, message: '请输入姓名', trigger: ['input', 'blur'] },
    { max: 50, message: '姓名不能超过 50 个字符', trigger: 'blur' }
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: ['input', 'blur'] },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: ['blur'] }
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  password:
    modalMode.value === 'create' && formModel.role !== 'staff'
      ? [
          { required: true, message: '后台账号必须设置密码', trigger: ['input', 'blur'] },
          { min: 6, max: 32, message: '密码长度为 6–32 位', trigger: 'blur' }
        ]
      : []
}));

/** 重置表单并打开弹窗。 */
async function openModal(mode: 'create' | 'edit', user?: AdminUser): Promise<void> {
  modalMode.value = mode;
  editingId.value = user?.id ?? null;
  editingSelf.value = user ? isSelf(user) : false;
  formModel.name = user?.name ?? '';
  formModel.phone = user?.phone ?? '';
  formModel.role = user?.role ?? 'staff';
  formModel.password = '';
  formModel.departmentIds = user?.departments.map((item) => item.id) ?? [];
  modalVisible.value = true;

  await nextTick();
  formRef.value?.restoreValidation();
}

async function submitEmployee(): Promise<void> {
  if (modalSaving.value) return;

  try {
    await formRef.value?.validate();
  } catch {
    return;
  }

  modalSaving.value = true;
  try {
    if (modalMode.value === 'create') {
      await createEmployee({
        name: formModel.name.trim(),
        phone: formModel.phone.trim(),
        role: formModel.role,
        password: formModel.role === 'staff' ? undefined : formModel.password,
        departmentIds: formModel.departmentIds
      });
      window.$message?.success('员工已新增');
    } else if (editingId.value !== null) {
      await updateEmployee(editingId.value, {
        name: formModel.name.trim(),
        phone: formModel.phone.trim(),
        role: formModel.role,
        departmentIds: formModel.departmentIds
      });
      window.$message?.success('员工信息已更新');
      if (editingSelf.value) {
        await authStore.initUserInfo();
      }
    }

    modalVisible.value = false;
    await loadEmployees();
  } catch {
    // 请求层已统一提示，保留弹窗供用户修正
  } finally {
    modalSaving.value = false;
  }
}

/** 重置密码弹窗 */
const passwordVisible = ref(false);
const passwordSaving = ref(false);
const passwordFormRef = ref<FormInst | null>(null);
const passwordTarget = ref<AdminUser | null>(null);
const passwordModel = reactive({
  password: '',
  confirmPassword: ''
});

const passwordRules: FormRules = {
  password: [
    { required: true, message: '请输入新密码', trigger: ['input', 'blur'] },
    { min: 6, max: 32, message: '密码长度为 6–32 位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: ['input', 'blur'] },
    {
      validator: (_rule: FormItemRule, value: string) => {
        if (value !== passwordModel.password) {
          return new Error('两次输入的密码不一致');
        }
        return true;
      },
      trigger: ['input', 'blur']
    }
  ]
};

async function openPasswordModal(user: AdminUser): Promise<void> {
  passwordTarget.value = user;
  passwordModel.password = '';
  passwordModel.confirmPassword = '';
  passwordVisible.value = true;
  await nextTick();
  passwordFormRef.value?.restoreValidation();
}

async function submitPassword(): Promise<void> {
  if (!passwordTarget.value || passwordSaving.value) return;

  try {
    await passwordFormRef.value?.validate();
  } catch {
    return;
  }

  passwordSaving.value = true;
  try {
    await resetEmployeePassword(passwordTarget.value.id, passwordModel.password);
    window.$message?.success('密码已重置');
    passwordVisible.value = false;
  } catch {
    // 请求层已统一提示
  } finally {
    passwordSaving.value = false;
  }
}

/** 启停、解绑等二次确认操作。 */
function confirmAction(
  title: string,
  content: string,
  action: () => Promise<void>
): void {
  window.$dialog?.warning({
    title,
    content,
    positiveText: '确认',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await action();
      } catch {
        // 请求层已统一提示
      }
    }
  });
}

async function toggleStatus(user: AdminUser): Promise<void> {
  const nextStatus = !user.isActive;
  confirmAction(
    nextStatus ? '启用账号' : '停用账号',
    nextStatus
      ? `确定启用「${user.name}」的账号吗？`
      : `停用后「${user.name}」将无法登录小程序或后台，确定继续吗？`,
    async () => {
      await setEmployeeStatus(user.id, nextStatus);
      window.$message?.success(nextStatus ? '账号已启用' : '账号已停用');
      await loadEmployees();
    }
  );
}

async function unbindOpenid(user: AdminUser): Promise<void> {
  confirmAction(
    '解绑微信',
    `解绑后「${user.name}」需要使用新微信重新绑定手机号，确定继续吗？`,
    async () => {
      await unbindEmployeeOpenid(user.id);
      window.$message?.success('微信已解绑');
      await loadEmployees();
    }
  );
}

async function handleUserAction(key: string, user: AdminUser): Promise<void> {
  switch (key) {
    case 'edit':
      await openModal('edit', user);
      break;
    case 'password':
      await openPasswordModal(user);
      break;
    case 'toggle':
      await toggleStatus(user);
      break;
    case 'unbind':
      await unbindOpenid(user);
      break;
    default:
      break;
  }
}

function getActionOptions(user: AdminUser): DropdownOption[] {
  return [
    { label: '编辑资料', key: 'edit' },
    {
      label: '重置密码',
      key: 'password',
      disabled: user.role === 'staff'
    },
    {
      label: user.isActive ? '停用账号' : '启用账号',
      key: 'toggle',
      disabled: isSelf(user)
    },
    {
      label: '解绑微信',
      key: 'unbind',
      disabled: !user.openidBound,
      props: {
        style: 'color: #d03050'
      }
    }
  ];
}

const columns: DataTableColumns<AdminUser> = [
  {
    title: '员工',
    key: 'name',
    width: 170,
    render: (row) =>
      h('div', { class: 'employee-cell' }, [
        h('span', { class: 'employee-cell__name' }, row.name),
        h('span', { class: 'employee-cell__phone' }, row.phone)
      ])
  },
  {
    title: '角色',
    key: 'role',
    width: 100,
    render: (row) =>
      h(
        NTag,
        {
          bordered: false,
          size: 'small',
          type: ROLE_COLORS[row.role]
        },
        { default: () => ROLE_LABELS[row.role] }
      )
  },
  {
    title: '所属部门',
    key: 'departments',
    minWidth: 190,
    render: (row) =>
      row.departments.length
        ? h(
            NSpace,
            { size: 4 },
            {
              default: () =>
                row.departments.map((department) =>
                  h(
                    NTag,
                    { key: department.id, size: 'small', bordered: false, type: 'default' },
                    { default: () => department.name }
                  )
                )
            }
          )
        : h('span', { class: 'cell-muted' }, '未分配')
  },
  {
    title: '微信',
    key: 'openidBound',
    width: 95,
    render: (row) =>
      h(
        'span',
        { class: row.openidBound ? 'cell-bound' : 'cell-muted' },
        row.openidBound ? '已绑定' : '未绑定'
      )
  },
  {
    title: '状态',
    key: 'isActive',
    width: 90,
    render: (row) =>
      h(
        NTag,
        { bordered: false, size: 'small', type: row.isActive ? 'success' : 'error' },
        { default: () => (row.isActive ? '正常' : '已停用') }
      )
  },
  {
    title: '操作',
    key: 'actions',
    width: 82,
    fixed: 'right',
    render: (row) =>
      h(
        NDropdown,
        {
          trigger: 'click',
          options: getActionOptions(row),
          onSelect: (key: string | number) => {
            void handleUserAction(String(key), row);
          }
        },
        {
          default: () =>
            h(NButton, { size: 'small', quaternary: true, type: 'primary' }, { default: () => '操作' })
        }
      )
  }
];

function pageChange(page: number): void {
  pagination.page = page;
  void loadEmployees();
}

function pageSizeChange(pageSize: number): void {
  pagination.pageSize = pageSize;
  pagination.page = 1;
  void loadEmployees();
}

onMounted(async () => {
  await Promise.all([loadDepartments(), loadEmployees()]);
});
</script>

<template>
  <div class="employees-page">
    <PageHeader title="员工管理" description="维护员工账号、角色、部门归属与微信绑定状态。">
      <template #actions>
        <NButton type="primary" @click="openModal('create')">
          <template #icon>
            <AppIcon name="plus" :size="15" />
          </template>
          新增员工
        </NButton>
      </template>
    </PageHeader>

    <NCard :bordered="false" class="filter-card card-wrapper">
      <div class="filter-row">
        <NInput
          v-model:value="filters.keyword"
          clearable
          placeholder="搜索姓名或手机号"
          class="filter-row__search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        >
          <template #prefix>
            <AppIcon name="search" :size="15" />
          </template>
        </NInput>

        <NSelect
          :value="filters.departmentId"
          :options="departmentOptions"
          clearable
          placeholder="全部部门"
          class="filter-row__select"
          @update:value="handleDepartmentChange"
        />

        <NSelect
          :value="filters.role"
          :options="roleOptions"
          clearable
          placeholder="全部角色"
          class="filter-row__select"
          @update:value="handleRoleChange"
        />

        <NButton type="primary" secondary @click="handleSearch">查询</NButton>
        <NButton quaternary @click="handleResetFilters">重置</NButton>
      </div>
    </NCard>

    <NCard :bordered="false" class="list-card card-wrapper">
      <template #header>
        <div class="list-card__header">
          <div>
            <strong>员工列表</strong>
            <span>共 {{ total }} 人</span>
          </div>
          <NButton quaternary circle size="small" aria-label="刷新" @click="loadEmployees">
            <AppIcon name="refresh" :size="15" />
          </NButton>
        </div>
      </template>

      <NDataTable
        v-if="!isMobile"
        remote
        :columns="columns"
        :data="users"
        :loading="loading"
        :row-key="(row: AdminUser) => row.id"
        :scroll-x="900"
        :bordered="false"
      />

      <NSpin v-else :show="loading">
        <div v-if="users.length" class="employee-cards">
          <article v-for="user in users" :key="user.id" class="employee-card">
            <div class="employee-card__head">
              <div class="employee-card__identity">
                <span class="employee-card__avatar">{{ user.name.slice(0, 1) }}</span>
                <div>
                  <strong>{{ user.name }}</strong>
                  <span>{{ user.phone }}</span>
                </div>
              </div>
              <NTag :bordered="false" size="small" :type="user.isActive ? 'success' : 'error'">
                {{ user.isActive ? '正常' : '已停用' }}
              </NTag>
            </div>

            <div class="employee-card__meta">
              <span>角色</span>
              <NTag :bordered="false" size="small" :type="ROLE_COLORS[user.role]">
                {{ ROLE_LABELS[user.role] }}
              </NTag>
            </div>

            <div class="employee-card__meta">
              <span>部门</span>
              <div class="employee-card__tags">
                <NTag
                  v-for="department in user.departments"
                  :key="department.id"
                  size="small"
                  :bordered="false"
                >
                  {{ department.name }}
                </NTag>
                <span v-if="!user.departments.length" class="cell-muted">未分配</span>
              </div>
            </div>

            <div class="employee-card__meta">
              <span>微信</span>
              <span :class="user.openidBound ? 'cell-bound' : 'cell-muted'">
                {{ user.openidBound ? '已绑定' : '未绑定' }}
              </span>
            </div>

            <div class="employee-card__actions">
              <NButton size="small" secondary @click="openModal('edit', user)">编辑</NButton>
              <NDropdown
                trigger="click"
                :options="getActionOptions(user)"
                @select="(key: string | number) => handleUserAction(String(key), user)"
              >
                <NButton size="small" quaternary type="primary">更多操作</NButton>
              </NDropdown>
            </div>
          </article>
        </div>
        <NEmpty v-else description="暂无员工" class="empty-state" />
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
    </NCard>

    <NModal
      v-model:show="modalVisible"
      preset="card"
      :title="modalMode === 'create' ? '新增员工' : '编辑员工'"
      :style="{ width: '560px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!modalSaving"
    >
      <NForm
        ref="formRef"
        :model="formModel"
        :rules="formRules"
        label-placement="top"
        :show-require-mark="false"
      >
        <div class="form-grid">
          <NFormItem label="姓名" path="name">
            <NInput v-model:value="formModel.name" maxlength="50" placeholder="请输入真实姓名" />
          </NFormItem>
          <NFormItem label="手机号" path="phone">
            <NInput
              v-model:value="formModel.phone"
              maxlength="11"
              placeholder="用于小程序登录绑定"
            />
          </NFormItem>
        </div>

        <NFormItem label="角色" path="role">
          <NSelect
            v-model:value="formModel.role"
            :options="roleOptions"
            :disabled="editingSelf"
            placeholder="请选择角色"
          />
          <template #feedback>
            <span v-if="editingSelf" class="form-tip">不能修改当前登录账号的角色。</span>
            <span v-else-if="modalMode === 'edit' && formModel.role !== 'staff'" class="form-tip">
              后台账号如需修改密码，请在列表中使用“重置密码”。
            </span>
          </template>
        </NFormItem>

        <NFormItem
          v-if="modalMode === 'create' && formModel.role !== 'staff'"
          label="登录密码"
          path="password"
        >
          <NInput
            v-model:value="formModel.password"
            type="password"
            show-password-on="click"
            maxlength="32"
            placeholder="6–32 位后台登录密码"
          />
        </NFormItem>

        <NFormItem label="所属部门" path="departmentIds">
          <NSelect
            v-model:value="formModel.departmentIds"
            :options="departmentOptions"
            multiple
            filterable
            clearable
            placeholder="可分配多个部门"
          />
        </NFormItem>
      </NForm>

      <template #footer>
        <div class="modal-footer">
          <NButton :disabled="modalSaving" @click="modalVisible = false">取消</NButton>
          <NButton type="primary" :loading="modalSaving" @click="submitEmployee">
            {{ modalMode === 'create' ? '创建员工' : '保存修改' }}
          </NButton>
        </div>
      </template>
    </NModal>

    <NModal
      v-model:show="passwordVisible"
      preset="card"
      :title="`重置密码${passwordTarget ? ' · ' + passwordTarget.name : ''}`"
      :style="{ width: '440px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!passwordSaving"
    >
      <NForm
        ref="passwordFormRef"
        :model="passwordModel"
        :rules="passwordRules"
        label-placement="top"
        :show-require-mark="false"
      >
        <NFormItem label="新密码" path="password">
          <NInput
            v-model:value="passwordModel.password"
            type="password"
            show-password-on="click"
            maxlength="32"
            placeholder="6–32 位密码"
          />
        </NFormItem>
        <NFormItem label="确认密码" path="confirmPassword">
          <NInput
            v-model:value="passwordModel.confirmPassword"
            type="password"
            show-password-on="click"
            maxlength="32"
            placeholder="再次输入新密码"
          />
        </NFormItem>
      </NForm>

      <template #footer>
        <div class="modal-footer">
          <NButton :disabled="passwordSaving" @click="passwordVisible = false">取消</NButton>
          <NButton type="primary" :loading="passwordSaving" @click="submitPassword">
            确认重置
          </NButton>
        </div>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
.filter-card,
.list-card {
  border-radius: 6px;
}

.filter-card {
  margin-bottom: 14px;
}

.filter-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.filter-row__search {
  width: 250px;
}

.filter-row__select {
  width: 160px;
}

.list-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.list-card__header strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.list-card__header span {
  margin-left: 9px;
  color: var(--soy-text-muted);
  font-size: 11.5px;
  font-weight: 400;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}

.employee-cards {
  display: grid;
  gap: 11px;
}

.employee-card {
  padding: 15px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fff;
}

.employee-card__head,
.employee-card__identity,
.employee-card__meta,
.employee-card__actions {
  display: flex;
  align-items: center;
}

.employee-card__head {
  justify-content: space-between;
  gap: 12px;
}

.employee-card__identity {
  min-width: 0;
  gap: 10px;
}

.employee-card__avatar {
  display: flex;
  width: 35px;
  height: 35px;
  flex: 0 0 35px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
  font-size: 13px;
  font-weight: 600;
}

.employee-card__identity div {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 2px;
}

.employee-card__identity strong {
  overflow: hidden;
  color: var(--soy-text);
  font-size: 13.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.employee-card__identity div span {
  color: var(--soy-text-muted);
  font-size: 11px;
}

.employee-card__meta {
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.employee-card__tags {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  flex-wrap: wrap;
}

.employee-card__actions {
  justify-content: flex-end;
  gap: 8px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid #f0f3f7;
}

.empty-state {
  padding: 30px 0;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 9px;
}

.form-tip {
  color: #96a1af;
  font-size: 11px;
  line-height: 1.5;
}

:deep(.employee-cell) {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

:deep(.employee-cell__name) {
  color: var(--soy-text);
  font-size: 13px;
  font-weight: 500;
}

:deep(.employee-cell__phone) {
  color: var(--soy-text-muted);
  font-size: 11px;
}

:deep(.cell-muted) {
  color: #a6afbb;
  font-size: 11.5px;
}

:deep(.cell-bound) {
  color: #52c41a;
  font-size: 11.5px;
}

@media (max-width: 700px) {
  .filter-row__search {
    width: 100%;
  }

  .filter-row__select {
    width: calc(50% - 5px);
  }

  .filter-row :deep(.n-button) {
    flex: 1;
  }

  .form-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }

  .pagination-wrap {
    justify-content: center;
    overflow-x: auto;
  }
}
</style>

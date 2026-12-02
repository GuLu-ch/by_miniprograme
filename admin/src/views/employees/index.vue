<script setup lang="ts">
import { computed, h, nextTick, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NDataTable,
  NDrawer,
  NDrawerContent,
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
import AvatarUploader from '@/components/avatar-uploader/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import UserAvatar from '@/components/user-avatar/index.vue';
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
import type { Department, Gender, UserRole } from '@/types/auth';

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

const GENDER_LABELS: Record<Gender, string> = {
  male: '男',
  female: '女'
};

type EmployeeStatus = 'active' | 'inactive';

const roleOptions: SelectOption[] = [
  { label: '员工', value: 'staff' },
  { label: '厨师', value: 'chef' },
  { label: '管理员', value: 'admin' }
];

const genderOptions: SelectOption[] = [
  { label: '男', value: 'male' },
  { label: '女', value: 'female' }
];

const statusOptions: SelectOption[] = [
  { label: '正常', value: 'active' },
  { label: '已停用', value: 'inactive' }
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
  gender: Gender | null;
  status: EmployeeStatus | null;
}>({
  keyword: '',
  departmentId: null,
  role: null,
  gender: null,
  status: null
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
      gender: filters.gender ?? undefined,
      isActive: filters.status === null ? undefined : filters.status === 'active',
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
  filters.gender = null;
  filters.status = null;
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

function handleGenderChange(value: Gender | null): void {
  filters.gender = value;
  handleSearch();
}

function handleStatusChange(value: EmployeeStatus | null): void {
  filters.status = value;
  handleSearch();
}

/** 新增 / 编辑弹窗 */
const modalVisible = ref(false);
const modalMode = ref<'create' | 'edit'>('create');
const modalSaving = ref(false);
const formRef = ref<FormInst | null>(null);
const editingId = ref<number | null>(null);
const editingSelf = ref(false);
const editingUser = ref<AdminUser | null>(null);

const formModel = reactive<{
  name: string;
  phone: string;
  role: UserRole;
  gender: Gender | null;
  avatarUrl: string;
  password: string;
  departmentIds: number[];
}>({
  name: '',
  phone: '',
  role: 'staff',
  gender: null,
  avatarUrl: '',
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
  editingUser.value = user ?? null;
  formModel.name = user?.name ?? '';
  formModel.phone = user?.phone ?? '';
  formModel.role = user?.role ?? 'staff';
  formModel.gender = user?.gender ?? null;
  formModel.avatarUrl = user?.avatarUrl ?? '';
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
        gender: formModel.gender,
        avatarUrl: formModel.avatarUrl || undefined,
        password: formModel.role === 'staff' ? undefined : formModel.password,
        departmentIds: formModel.departmentIds
      });
      window.$message?.success('员工已新增');
    } else if (editingId.value !== null) {
      await updateEmployee(editingId.value, {
        name: formModel.name.trim(),
        phone: formModel.phone.trim(),
        role: formModel.role,
        gender: formModel.gender,
        avatarUrl: formModel.avatarUrl,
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

/** 员工详情抽屉 */
const detailVisible = ref(false);
const detailUser = ref<AdminUser | null>(null);

function openDetail(user: AdminUser): void {
  detailUser.value = user;
  detailVisible.value = true;
}

async function handleDetailEdit(): Promise<void> {
  const user = detailUser.value;
  if (!user) return;
  detailVisible.value = false;
  await openModal('edit', user);
}

function handleDetailPassword(): void {
  const user = detailUser.value;
  if (!user) return;
  detailVisible.value = false;
  void openPasswordModal(user);
}

function handleDetailToggle(): void {
  const user = detailUser.value;
  if (!user) return;
  detailVisible.value = false;
  void toggleStatus(user);
}

function handleDetailUnbind(): void {
  const user = detailUser.value;
  if (!user) return;
  detailVisible.value = false;
  void unbindOpenid(user);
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
    case 'detail':
      openDetail(user);
      break;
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
    { label: '查看详情', key: 'detail' },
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

/** 日期只展示到天，详情中展示完整时间。 */
function formatDate(value?: string): string {
  return value ? value.slice(0, 10) : '—';
}

const columns: DataTableColumns<AdminUser> = [
  {
    title: '员工',
    key: 'name',
    width: 220,
    render: (row) =>
      h('div', { class: 'employee-cell' }, [
        h(UserAvatar, {
          src: row.avatarUrl,
          name: row.name,
          size: 36
        }),
        h('div', { class: 'employee-cell__info' }, [
          h('span', { class: 'employee-cell__name' }, row.name),
          h('span', { class: 'employee-cell__phone' }, row.phone)
        ])
      ])
  },
  {
    title: '性别',
    key: 'gender',
    width: 82,
    render: (row) =>
      row.gender
        ? h('span', { class: 'gender-cell' }, [
            h('span', { class: `gender-cell__dot gender-cell__dot--${row.gender}` }),
            GENDER_LABELS[row.gender]
          ])
        : h('span', { class: 'cell-muted' }, '未设置')
  },
  {
    title: '角色',
    key: 'role',
    width: 92,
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
    width: 88,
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
    width: 88,
    render: (row) =>
      h(
        NTag,
        { bordered: false, size: 'small', type: row.isActive ? 'success' : 'error' },
        { default: () => (row.isActive ? '正常' : '已停用') }
      )
  },
  {
    title: '加入时间',
    key: 'createdAt',
    width: 116,
    render: (row) => h('span', { class: 'cell-date' }, formatDate(row.createdAt))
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
    <PageHeader
      title="员工管理"
      description="维护员工头像、性别、账号、角色、部门归属与微信绑定状态。"
    >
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

        <NSelect
          :value="filters.gender"
          :options="genderOptions"
          clearable
          placeholder="全部性别"
          class="filter-row__select filter-row__select--narrow"
          @update:value="handleGenderChange"
        />

        <NSelect
          :value="filters.status"
          :options="statusOptions"
          clearable
          placeholder="全部状态"
          class="filter-row__select filter-row__select--narrow"
          @update:value="handleStatusChange"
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
        :scroll-x="1040"
        :bordered="false"
      />

      <NSpin v-else :show="loading">
        <div v-if="users.length" class="employee-cards">
          <article v-for="user in users" :key="user.id" class="employee-card">
            <div class="employee-card__head">
              <div class="employee-card__identity">
                <UserAvatar :src="user.avatarUrl" :name="user.name" :size="40" />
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
              <span>性别</span>
              <span v-if="user.gender" class="gender-cell">
                <span class="gender-cell__dot" :class="`gender-cell__dot--${user.gender}`"></span>
                {{ GENDER_LABELS[user.gender] }}
              </span>
              <span v-else class="cell-muted">未设置</span>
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

            <div class="employee-card__meta">
              <span>加入时间</span>
              <span class="cell-date">{{ formatDate(user.createdAt) }}</span>
            </div>

            <div class="employee-card__actions">
              <NButton size="small" secondary @click="openDetail(user)">详情</NButton>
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
      :title="modalMode === 'create' ? '新增员工' : '编辑员工资料'"
      :style="{
        width: '680px',
        maxWidth: 'calc(100vw - 28px)',
        maxHeight: 'calc(100vh - 16px)'
      }"
      content-style="max-height: calc(100vh - 180px); overflow-y: auto;"
      :mask-closable="!modalSaving"
    >
      <NForm
        ref="formRef"
        :model="formModel"
        :rules="formRules"
        label-placement="top"
        :show-require-mark="false"
      >
        <div class="form-avatar">
          <span class="form-avatar__label">员工头像</span>
          <AvatarUploader
            v-model:value="formModel.avatarUrl"
            :name="formModel.name || '员工'"
            :size="76"
            :disabled="modalSaving"
          />
        </div>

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

        <div class="form-grid">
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

          <NFormItem label="性别" path="gender">
            <NSelect
              v-model:value="formModel.gender"
              :options="genderOptions"
              clearable
              placeholder="请选择性别（选填）"
            />
          </NFormItem>
        </div>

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

        <div v-if="modalMode === 'edit' && editingUser" class="account-meta">
          <div class="account-meta__head">
            <strong>账号信息</strong>
            <span>系统记录，账号状态与微信绑定请在列表操作中修改</span>
          </div>
          <div class="account-meta__grid">
            <div class="account-meta__item">
              <span>账号状态</span>
              <NTag :bordered="false" size="small" :type="editingUser.isActive ? 'success' : 'error'">
                {{ editingUser.isActive ? '正常' : '已停用' }}
              </NTag>
            </div>
            <div class="account-meta__item">
              <span>微信绑定</span>
              <strong :class="editingUser.openidBound ? 'cell-bound' : 'cell-muted'">
                {{ editingUser.openidBound ? '已绑定' : '未绑定' }}
              </strong>
            </div>
            <div class="account-meta__item">
              <span>加入时间</span>
              <strong>{{ editingUser.createdAt }}</strong>
            </div>
            <div class="account-meta__item">
              <span>最近更新</span>
              <strong>{{ editingUser.updatedAt }}</strong>
            </div>
          </div>
        </div>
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

    <NDrawer
      v-model:show="detailVisible"
      placement="right"
      :width="isMobile ? '100%' : 440"
    >
      <NDrawerContent title="员工详情" closable :native-scrollbar="false">
        <div v-if="detailUser" class="detail">
          <div class="detail-head">
            <UserAvatar :src="detailUser.avatarUrl" :name="detailUser.name" :size="64" />
            <div class="detail-head__main">
              <h3>{{ detailUser.name }}</h3>
              <p>{{ detailUser.phone }}</p>
              <div class="detail-head__tags">
                <NTag :bordered="false" size="small" :type="ROLE_COLORS[detailUser.role]">
                  {{ ROLE_LABELS[detailUser.role] }}
                </NTag>
                <NTag :bordered="false" size="small" :type="detailUser.isActive ? 'success' : 'error'">
                  {{ detailUser.isActive ? '正常' : '已停用' }}
                </NTag>
              </div>
            </div>
          </div>

          <div class="detail-section">
            <h4>基本信息</h4>
            <div class="detail-row">
              <span>性别</span>
              <span v-if="detailUser.gender" class="gender-cell">
                <span class="gender-cell__dot" :class="`gender-cell__dot--${detailUser.gender}`"></span>
                {{ GENDER_LABELS[detailUser.gender] }}
              </span>
              <span v-else class="cell-muted">未设置</span>
            </div>
            <div class="detail-row">
              <span>所属部门</span>
              <div class="detail-tags">
                <NTag
                  v-for="department in detailUser.departments"
                  :key="department.id"
                  size="small"
                  :bordered="false"
                >
                  {{ department.name }}
                </NTag>
                <span v-if="!detailUser.departments.length" class="cell-muted">未分配</span>
              </div>
            </div>
            <div class="detail-row">
              <span>微信绑定</span>
              <strong :class="detailUser.openidBound ? 'cell-bound' : 'cell-muted'">
                {{ detailUser.openidBound ? '已绑定' : '未绑定' }}
              </strong>
            </div>
            <div class="detail-row">
              <span>加入时间</span>
              <strong>{{ detailUser.createdAt }}</strong>
            </div>
            <div class="detail-row">
              <span>最近更新</span>
              <strong>{{ detailUser.updatedAt }}</strong>
            </div>
          </div>

          <div class="detail-section">
            <h4>账号操作</h4>
            <div class="detail-actions">
              <NButton type="primary" @click="handleDetailEdit">编辑资料</NButton>
              <NButton secondary :disabled="detailUser.role === 'staff'" @click="handleDetailPassword">
                重置密码
              </NButton>
              <NButton secondary :disabled="isSelf(detailUser)" @click="handleDetailToggle">
                {{ detailUser.isActive ? '停用账号' : '启用账号' }}
              </NButton>
              <NButton
                quaternary
                type="error"
                :disabled="!detailUser.openidBound"
                @click="handleDetailUnbind"
              >
                解绑微信
              </NButton>
            </div>
            <p class="detail-tip">停用账号、重置密码或解绑微信后，相关旧登录凭证会立即失效。</p>
          </div>
        </div>
        <NEmpty v-else description="暂无员工信息" class="empty-state" />
      </NDrawerContent>
    </NDrawer>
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

.filter-row__select--narrow {
  width: 130px;
}

:deep(.employee-cell) {
  display: flex;
  align-items: center;
  gap: 10px;
}

:deep(.employee-cell__info) {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;
}

:deep(.employee-cell__name) {
  overflow: hidden;
  color: var(--soy-text);
  font-size: 13px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

:deep(.employee-cell__phone) {
  color: var(--soy-text-muted);
  font-size: 11px;
}

:deep(.gender-cell) {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--soy-text-secondary);
  font-size: 12px;
}

:deep(.gender-cell__dot) {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #9ca3af;
}

:deep(.gender-cell__dot--male) {
  background: #2080f0;
}

:deep(.gender-cell__dot--female) {
  background: #eb2f96;
}

:deep(.cell-date) {
  color: var(--soy-text-muted);
  font-size: 12px;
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

.form-avatar {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-bottom: 20px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--soy-border);
}

.form-avatar__label {
  flex: 0 0 64px;
  color: var(--soy-text-secondary);
  font-size: 13px;
  font-weight: 500;
}

.account-meta {
  margin-top: 4px;
  padding: 14px 16px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fafafc;
}

.account-meta__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 12px;
}

.account-meta__head strong {
  color: var(--soy-text);
  font-size: 13px;
  font-weight: 500;
}

.account-meta__head span {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.account-meta__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 24px;
}

.account-meta__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
}

.account-meta__item > span {
  color: var(--soy-text-muted);
}

.account-meta__item strong {
  color: var(--soy-text-secondary);
  font-size: 12px;
  font-weight: 500;
}

.detail {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.detail-head {
  display: flex;
  align-items: center;
  gap: 16px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--soy-border);
}

.detail-head__main h3 {
  margin: 0;
  color: var(--soy-text);
  font-size: 18px;
  font-weight: 600;
}

.detail-head__main p {
  margin: 4px 0 9px;
  color: var(--soy-text-muted);
  font-size: 13px;
}

.detail-head__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.detail-section h4 {
  margin: 0 0 8px;
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.detail-row {
  display: flex;
  min-height: 36px;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 8px 0;
  border-bottom: 1px solid var(--soy-border);
  font-size: 13px;
}

.detail-row:last-child {
  border-bottom: none;
}

.detail-row > span:first-child {
  flex-shrink: 0;
  color: var(--soy-text-muted);
}

.detail-row strong {
  color: var(--soy-text-secondary);
  font-size: 13px;
  font-weight: 500;
  text-align: right;
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 4px;
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.detail-tip {
  margin: 12px 0 0;
  color: var(--soy-text-muted);
  font-size: 12px;
  line-height: 1.6;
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

  .form-avatar {
    gap: 12px;
  }

  .account-meta__grid {
    grid-template-columns: 1fr;
  }

  .pagination-wrap {
    justify-content: center;
    overflow-x: auto;
  }
}
</style>

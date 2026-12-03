<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { NCard, NList, NListItem, NStatistic, NTag } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import { ADMIN_MENU } from '@/router/menu';
import { fetchDepartments, fetchEmployees } from '@/service/api/employee';
import { useAuthStore } from '@/store/modules/auth';
import type { UserRole } from '@/types/auth';

defineOptions({
  name: 'HomePage'
});

interface QuickAction {
  title: string;
  desc: string;
  icon: string;
  gradient: string;
  roles: UserRole[];
  routeName?: string;
  action?: 'security';
}

const ROLE_LABELS: Record<UserRole, string> = {
  admin: '管理员',
  chef: '厨师',
  staff: '员工'
};

const QUICK_ACTIONS: QuickAction[] = [
  {
    title: '员工管理',
    desc: '维护员工账号、角色与部门归属',
    icon: 'users',
    gradient: 'linear-gradient(to right bottom, #ec4786, #b955a4)',
    roles: ['admin'],
    routeName: 'employees'
  },
  {
    title: '部门管理',
    desc: '维护组织架构与部门信息',
    icon: 'building',
    gradient: 'linear-gradient(to right bottom, #865ec0, #5144b4)',
    roles: ['admin'],
    routeName: 'departments'
  },
  {
    title: '食堂管理',
    desc: '进入菜单、预约与评价工作区',
    icon: 'canteen',
    gradient: 'linear-gradient(to right bottom, #56cdf3, #719de3)',
    roles: ['admin', 'chef'],
    routeName: 'canteen'
  },
  {
    title: '账号安全',
    desc: '了解账号与登录凭证安全须知',
    icon: 'shield',
    gradient: 'linear-gradient(to right bottom, #fcbc25, #f68057)',
    roles: ['admin', 'chef'],
    action: 'security'
  }
];

const router = useRouter();
const authStore = useAuthStore();
const user = computed(() => authStore.userInfo);
const roleLabel = computed(() => (user.value ? ROLE_LABELS[user.value.role] : '—'));
const departmentText = computed(() => {
  const names = user.value?.departments.map((item) => item.name) ?? [];
  return names.join(' / ') || '未分配部门';
});
const avatarText = computed(() => user.value?.name?.slice(0, 1) || '博');
const greeting = computed(() => {
  const hour = new Date().getHours();
  if (hour < 6) return '夜深了';
  if (hour < 9) return '早上好';
  if (hour < 12) return '上午好';
  if (hour < 14) return '中午好';
  if (hour < 18) return '下午好';
  return '晚上好';
});
const todayText = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  weekday: 'long'
}).format(new Date());

const actions = computed(() => {
  const role = user.value?.role;
  return QUICK_ACTIONS.filter((item) => role && item.roles.includes(role));
});

const modules = computed(() => {
  const role = user.value?.role;
  return ADMIN_MENU.filter(
    (item) => item.routeName !== 'home' && role && item.roles.includes(role)
  );
});

const employeeTotal = ref<number | null>(null);
const departmentTotal = ref<number | null>(null);

const stats = computed(() => {
  if (user.value?.role === 'admin') {
    return [
      { label: '员工总数', value: employeeTotal.value ?? '—' },
      { label: '部门数量', value: departmentTotal.value ?? '—' },
      { label: '当前角色', value: roleLabel.value }
    ];
  }

  return [
    { label: '当前角色', value: roleLabel.value },
    { label: '所属部门', value: user.value?.departments.length ?? 0 },
    { label: '可用模块', value: actions.value.length }
  ];
});

/** 管理员进入工作台时加载真实的员工与部门数量。 */
async function loadOverview(): Promise<void> {
  if (user.value?.role !== 'admin') return;

  const [employeeResult, departmentResult] = await Promise.allSettled([
    fetchEmployees({ page: 1, pageSize: 1 }),
    fetchDepartments()
  ]);

  if (employeeResult.status === 'fulfilled') {
    employeeTotal.value = employeeResult.value.total;
  }
  if (departmentResult.status === 'fulfilled') {
    departmentTotal.value = departmentResult.value.length;
  }
}

/** 快捷入口：支持路由跳转和账号安全提示。 */
async function handleQuickAction(action: QuickAction): Promise<void> {
  if (action.action === 'security') {
    window.$dialog?.info({
      title: '账号安全提示',
      content: '停用员工账号、重置密码或解绑微信后，相关旧登录凭证会立即失效。',
      positiveText: '知道了'
    });
    return;
  }

  if (action.routeName) {
    await router.push({ name: action.routeName });
  }
}

/** 功能导航点击：分组菜单跳转到第一个子菜单。 */
async function handleModuleClick(item: (typeof ADMIN_MENU)[number]): Promise<void> {
  const target = item.routeName ?? item.children?.[0]?.routeName;
  if (target) await router.push({ name: target });
}

onMounted(loadOverview);
</script>

<template>
  <div class="home-page">
    <NCard :bordered="false" class="card-wrapper" content-style="padding: 24px;">
      <div class="welcome-grid">
        <div class="welcome-main">
          <div class="welcome-avatar">{{ avatarText }}</div>
          <div class="welcome-copy">
            <h3>{{ greeting }}，{{ user?.name || '管理员' }}，欢迎回来！</h3>
            <p>{{ todayText }}，欢迎回到博涯小程序管理后台。</p>
          </div>
        </div>

        <div class="welcome-stats">
          <NStatistic
            v-for="item in stats"
            :key="item.label"
            :label="item.label"
            :value="item.value"
            class="welcome-stat"
          />
        </div>
      </div>
    </NCard>

    <NCard :bordered="false" class="card-wrapper" content-style="padding: 16px;">
      <div class="quick-grid">
        <button
          v-for="action in actions"
          :key="action.title"
          type="button"
          class="quick-tile"
          :style="{ backgroundImage: action.gradient }"
          @click="handleQuickAction(action)"
        >
          <div class="quick-tile__head">
            <h3>{{ action.title }}</h3>
            <AppIcon :name="action.icon" :size="34" class="quick-tile__icon" />
          </div>
          <p>{{ action.desc }}</p>
          <span class="quick-tile__arrow">
            <AppIcon name="arrow-right" :size="16" />
          </span>
        </button>
      </div>
    </NCard>

    <div class="home-bottom">
      <NCard title="功能导航" :bordered="false" class="card-wrapper" size="small">
        <NList :show-divider="true" class="module-list">
          <NListItem
            v-for="item in modules"
            :key="item.key"
            class="module-item"
            @click="handleModuleClick(item)"
          >
            <template #prefix>
              <span class="module-icon">
                <AppIcon :name="item.icon" :size="18" />
              </span>
            </template>
            <div class="module-body">
              <strong>{{ item.label }}</strong>
              <span>{{ item.description }}</span>
            </div>
            <template #suffix>
              <AppIcon name="chevron-right" :size="15" class="module-arrow" />
            </template>
          </NListItem>
        </NList>
      </NCard>

      <NCard title="账号信息" :bordered="false" class="card-wrapper" size="small">
        <div class="account-list">
          <div class="account-row">
            <span>姓名</span>
            <strong>{{ user?.name || '—' }}</strong>
          </div>
          <div class="account-row">
            <span>手机号</span>
            <strong>{{ user?.phone || '—' }}</strong>
          </div>
          <div class="account-row">
            <span>角色</span>
            <NTag :bordered="false" size="small" type="info">{{ roleLabel }}</NTag>
          </div>
          <div class="account-row">
            <span>所属部门</span>
            <strong class="account-row__text">{{ departmentText }}</strong>
          </div>
          <div class="account-row">
            <span>账号状态</span>
            <span class="account-status">
              <span class="account-status__dot"></span>
              正常
            </span>
          </div>
        </div>
      </NCard>
    </div>
  </div>
</template>

<style scoped>
.home-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.welcome-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.8fr) minmax(320px, 1fr);
  align-items: center;
  gap: 24px;
}

.welcome-main {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 16px;
}

.welcome-avatar {
  display: flex;
  width: 72px;
  height: 72px;
  flex: 0 0 72px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: linear-gradient(135deg, #646cff, #9ca2ff);
  box-shadow: 0 8px 20px rgb(100 108 255 / 22%);
  color: #fff;
  font-size: 30px;
  font-weight: 600;
}

.welcome-copy {
  min-width: 0;
}

.welcome-copy h3 {
  margin: 0;
  color: var(--soy-text);
  font-size: 18px;
  font-weight: 600;
  line-height: 1.5;
}

.welcome-copy p {
  margin: 6px 0 0;
  color: #999;
  font-size: 14px;
  line-height: 1.7;
}

.welcome-stats {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 24px;
}

.welcome-stat {
  min-width: 76px;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.quick-tile {
  position: relative;
  display: flex;
  min-height: 132px;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  overflow: hidden;
  padding: 16px 18px;
  border: none;
  border-radius: 6px;
  color: #fff;
  cursor: pointer;
  text-align: left;
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.quick-tile:hover {
  box-shadow: 0 10px 24px rgb(31 34 37 / 16%);
  transform: translateY(-2px);
}

.quick-tile::after {
  position: absolute;
  top: -46px;
  right: -30px;
  width: 128px;
  height: 128px;
  border: 1px solid rgb(255 255 255 / 16%);
  border-radius: 50%;
  content: '';
}

.quick-tile__head {
  display: flex;
  width: 100%;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.quick-tile__head h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 500;
}

.quick-tile__icon {
  flex-shrink: 0;
  opacity: 0.45;
}

.quick-tile p {
  margin: 10px 0 0;
  color: rgb(255 255 255 / 78%);
  font-size: 12.5px;
  line-height: 1.6;
}

.quick-tile__arrow {
  position: absolute;
  right: 18px;
  bottom: 15px;
  display: inline-flex;
  opacity: 0.72;
}

.home-bottom {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(300px, 1fr);
  align-items: start;
  gap: 16px;
}

.module-list {
  margin: -4px 0;
}

.module-item {
  cursor: pointer;
}

.module-icon {
  display: inline-flex;
  width: 38px;
  height: 38px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

.module-body {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 3px;
}

.module-body strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.module-body span {
  color: var(--soy-text-muted);
  font-size: 12.5px;
}

.module-arrow {
  color: #b8bcc4;
}

.account-list {
  display: flex;
  flex-direction: column;
}

.account-row {
  display: flex;
  min-height: 42px;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid var(--soy-border);
}

.account-row:last-child {
  border-bottom: none;
}

.account-row > span:first-child {
  flex-shrink: 0;
  color: var(--soy-text-muted);
  font-size: 13px;
}

.account-row strong {
  overflow: hidden;
  color: var(--soy-text-secondary);
  font-size: 13px;
  font-weight: 500;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.account-row__text {
  max-width: 62%;
}

.account-status {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #52c41a;
  font-size: 13px;
}

.account-status__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #52c41a;
}

@media (max-width: 1100px) {
  .welcome-grid {
    grid-template-columns: 1fr;
  }

  .welcome-stats {
    justify-content: flex-start;
    padding-left: 88px;
  }
}

@media (max-width: 900px) {
  .quick-grid,
  .home-bottom {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .welcome-avatar {
    width: 54px;
    height: 54px;
    flex-basis: 54px;
    font-size: 22px;
  }

  .welcome-copy h3 {
    font-size: 16px;
  }

  .welcome-stats {
    padding-left: 0;
  }

  .quick-tile {
    min-height: 118px;
  }
}
</style>

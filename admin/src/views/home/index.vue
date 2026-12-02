<script setup lang="ts">
import { computed } from 'vue';
import { useRouter } from 'vue-router';
import { NButton, NTag } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { useAuthStore } from '@/store/modules/auth';
import type { UserRole } from '@/types/auth';

defineOptions({
  name: 'HomePage'
});

const ROLE_LABELS: Record<UserRole, string> = {
  admin: '管理员',
  chef: '厨师',
  staff: '员工'
};

interface QuickAction {
  title: string;
  desc: string;
  routeName: string;
  icon: string;
  roles: UserRole[];
}

const QUICK_ACTIONS: QuickAction[] = [
  {
    title: '员工管理',
    desc: '维护员工账号、角色和部门归属',
    routeName: 'employees',
    icon: 'users',
    roles: ['admin']
  },
  {
    title: '部门管理',
    desc: '维护组织架构和部门信息',
    routeName: 'departments',
    icon: 'building',
    roles: ['admin']
  },
  {
    title: '食堂管理',
    desc: '进入菜单、预约与评价工作区',
    routeName: 'canteen',
    icon: 'canteen',
    roles: ['admin', 'chef']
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
const actions = computed(() => {
  const role = user.value?.role;
  return QUICK_ACTIONS.filter((item) => role && item.roles.includes(role));
});
const todayText = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  weekday: 'long'
}).format(new Date());
</script>

<template>
  <div class="home-page">
    <PageHeader title="工作台" :description="`${todayText}，欢迎回到博涯小程序管理后台。`" />

    <section class="welcome-card">
      <div class="welcome-card__content">
        <p class="welcome-card__eyebrow">WELCOME BACK</p>
        <h1>{{ user?.name || '管理员' }}，欢迎回来</h1>
        <p class="welcome-card__desc">
          在左侧导航中管理员工与组织架构，或进入食堂管理工作区。管理操作会实时同步到小程序。
        </p>

        <div class="welcome-card__meta">
          <div>
            <span>当前角色</span>
            <strong>{{ roleLabel }}</strong>
          </div>
          <div>
            <span>所属部门</span>
            <strong>{{ departmentText }}</strong>
          </div>
          <div>
            <span>账号</span>
            <strong>{{ user?.phone || '—' }}</strong>
          </div>
        </div>
      </div>

      <div class="welcome-card__visual" aria-hidden="true">
        <div class="visual-ring visual-ring--outer"></div>
        <div class="visual-ring visual-ring--inner"></div>
        <div class="visual-core">
          <span>CONSOLE</span>
          <strong>管理工作台</strong>
        </div>
      </div>
    </section>

    <div class="quick-head">
      <h2>快捷入口</h2>
      <NTag :bordered="false" type="info" size="small">{{ roleLabel }}</NTag>
    </div>

    <section class="quick-grid">
      <button
        v-for="(action, index) in actions"
        :key="action.routeName"
        class="quick-card"
        type="button"
        :style="{ animationDelay: `${index * 55}ms` }"
        @click="router.push({ name: action.routeName })"
      >
        <span class="quick-card__icon">
          <AppIcon :name="action.icon" :size="20" />
        </span>
        <span class="quick-card__body">
          <strong>{{ action.title }}</strong>
          <span>{{ action.desc }}</span>
        </span>
        <span class="quick-card__arrow">
          <AppIcon name="chevron-down" :size="14" />
        </span>
      </button>
    </section>

    <section v-if="user?.role === 'admin'" class="tip-card">
      <div>
        <strong>账号安全提示</strong>
        <p>停用员工账号、重置密码或解绑微信后，相关旧登录凭证会立即失效。</p>
      </div>
      <NButton text type="primary" @click="router.push({ name: 'employees' })">
        前往员工管理
      </NButton>
    </section>
  </div>
</template>

<style scoped>
.welcome-card {
  position: relative;
  display: grid;
  min-height: 320px;
  grid-template-columns: minmax(0, 1.2fr) minmax(260px, 0.8fr);
  align-items: center;
  overflow: hidden;
  padding: clamp(28px, 4.5vw, 48px);
  border-radius: 22px;
  background: linear-gradient(145deg, #173f9c 0%, #2f6fed 55%, #5c97fb 100%);
  box-shadow: 0 20px 50px rgb(29 72 157 / 18%);
  color: #fff;
}

.welcome-card::before {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(110deg, rgb(255 255 255 / 7%), transparent 45%),
    radial-gradient(circle at 80% 18%, rgb(255 255 255 / 12%), transparent 28%);
  content: '';
}

.welcome-card__content,
.welcome-card__visual {
  position: relative;
  z-index: 1;
}

.welcome-card__eyebrow {
  margin: 0;
  color: rgb(255 255 255 / 55%);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.22em;
}

.welcome-card h1 {
  margin: 14px 0 0;
  font-size: clamp(27px, 3vw, 39px);
  font-weight: 650;
  letter-spacing: -0.035em;
}

.welcome-card__desc {
  max-width: 540px;
  margin: 14px 0 0;
  color: rgb(255 255 255 / 66%);
  font-size: 13.5px;
  line-height: 1.85;
}

.welcome-card__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 34px;
  margin-top: 32px;
}

.welcome-card__meta div {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.welcome-card__meta span {
  color: rgb(255 255 255 / 46%);
  font-size: 10.5px;
}

.welcome-card__meta strong {
  font-size: 12.5px;
  font-weight: 500;
}

.welcome-card__visual {
  display: flex;
  min-height: 220px;
  align-items: center;
  justify-content: center;
}

.visual-ring {
  position: absolute;
  border: 1px solid rgb(255 255 255 / 18%);
  border-radius: 50%;
}

.visual-ring--outer {
  width: 270px;
  height: 270px;
  box-shadow:
    0 0 0 32px rgb(255 255 255 / 3%),
    0 0 0 68px rgb(255 255 255 / 2%);
}

.visual-ring--inner {
  width: 178px;
  height: 178px;
  border-color: rgb(255 255 255 / 24%);
}

.visual-core {
  position: relative;
  z-index: 1;
  display: flex;
  width: 146px;
  height: 146px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 1px solid rgb(255 255 255 / 18%);
  border-radius: 50%;
  background: rgb(255 255 255 / 9%);
  backdrop-filter: blur(8px);
  text-align: center;
}

.visual-core span {
  color: rgb(255 255 255 / 50%);
  font-size: 9.5px;
  letter-spacing: 0.12em;
}

.visual-core strong {
  margin-top: 8px;
  font-size: 13px;
  font-weight: 550;
}

.quick-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 24px 0 12px;
}

.quick-head h2 {
  margin: 0;
  color: #2a3748;
  font-size: 15px;
  font-weight: 600;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 13px;
}

.quick-card {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 18px;
  border: 1px solid #e8edf4;
  border-radius: 15px;
  background: #fff;
  color: #2c394a;
  cursor: pointer;
  text-align: left;
  transition:
    border-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
  animation: card-in 0.35s ease both;
}

.quick-card:hover {
  border-color: #cbd9f6;
  box-shadow: 0 8px 24px rgb(40 78 145 / 8%);
  transform: translateY(-2px);
}

.quick-card__icon {
  display: flex;
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  background: #edf3ff;
  color: #2f6fed;
}

.quick-card__body {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 5px;
}

.quick-card__body strong {
  font-size: 13.5px;
  font-weight: 600;
}

.quick-card__body span {
  overflow: hidden;
  color: #929dab;
  font-size: 11.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.quick-card__arrow {
  display: flex;
  transform: rotate(-90deg);
  color: #b3bcc7;
}

.tip-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-top: 18px;
  padding: 18px 20px;
  border: 1px solid #e7ecf4;
  border-radius: 14px;
  background: #fff;
}

.tip-card strong {
  color: #344254;
  font-size: 12.5px;
}

.tip-card p {
  margin: 5px 0 0;
  color: #99a3b1;
  font-size: 11.5px;
}

@keyframes card-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 900px) {
  .welcome-card {
    grid-template-columns: 1fr;
  }

  .welcome-card__visual {
    display: none;
  }

  .quick-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .welcome-card {
    padding: 25px 21px;
    border-radius: 18px;
  }

  .welcome-card__meta {
    gap: 20px;
  }

  .tip-card {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

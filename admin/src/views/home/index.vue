<script setup lang="ts">
import { computed } from 'vue';
import { useRouter } from 'vue-router';
import { NButton, NTag } from 'naive-ui';
import BrandLogo from '@/components/brand-logo/index.vue';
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

const router = useRouter();
const authStore = useAuthStore();
const user = computed(() => authStore.userInfo);
const roleLabel = computed(() => (user.value ? ROLE_LABELS[user.value.role] : '—'));
const departmentText = computed(() => {
  const names = user.value?.departments.map((item) => item.name) ?? [];
  return names.join(' / ') || '未分配部门';
});

/** 退出登录并回到登录页。 */
async function handleLogout(): Promise<void> {
  authStore.resetAuth();
  window.$message?.success('已退出登录');
  await router.replace({ name: 'login' });
}
</script>

<template>
  <div class="home-page">
    <header class="home-header">
      <BrandLogo />
      <div class="home-header__actions">
        <NTag :bordered="false" type="info" size="small">{{ roleLabel }}</NTag>
        <NButton quaternary size="small" @click="handleLogout">退出登录</NButton>
      </div>
    </header>

    <main class="home-main">
      <section class="welcome-card">
        <div class="welcome-card__content">
          <p class="welcome-card__eyebrow">WELCOME BACK</p>
          <h1>{{ user?.name || '管理员' }}，欢迎回来</h1>
          <p class="welcome-card__desc">
            后台基础框架和登录会话已就绪。下一阶段将接入统一布局、侧边栏和业务管理页面。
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
            <strong>基础框架已就绪</strong>
          </div>
        </div>
      </section>

      <section class="next-grid">
        <article class="next-card">
          <span class="next-card__index">NEXT / 01</span>
          <h2>基础布局</h2>
          <p>侧边栏、顶部导航与移动端抽屉将在 7.4 接入。</p>
        </article>
        <article class="next-card">
          <span class="next-card__index">NEXT / 02</span>
          <h2>角色菜单</h2>
          <p>管理员与厨师按权限展示不同功能入口。</p>
        </article>
        <article class="next-card">
          <span class="next-card__index">NEXT / 03</span>
          <h2>业务模块</h2>
          <p>从员工、部门和食堂管理开始逐步交付。</p>
        </article>
      </section>
    </main>

    <footer class="home-footer">
      <span>博涯小程序管理后台</span>
      <span>内部管理系统</span>
    </footer>
  </div>
</template>

<style scoped>
.home-page {
  display: flex;
  min-height: 100vh;
  flex-direction: column;
  background:
    radial-gradient(circle at 92% 4%, rgb(47 111 237 / 7%), transparent 25%),
    #f4f6fa;
}

.home-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px clamp(20px, 4vw, 52px);
  border-bottom: 1px solid #e8edf4;
  background: rgb(255 255 255 / 86%);
  backdrop-filter: blur(14px);
}

.home-header__actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.home-main {
  width: min(1180px, calc(100% - 40px));
  margin: 0 auto;
  padding: clamp(28px, 5vw, 58px) 0;
}

.welcome-card {
  position: relative;
  display: grid;
  min-height: 360px;
  grid-template-columns: minmax(0, 1.2fr) minmax(280px, 0.8fr);
  align-items: center;
  overflow: hidden;
  padding: clamp(30px, 5vw, 58px);
  border-radius: 26px;
  background: linear-gradient(145deg, #173f9c 0%, #2f6fed 55%, #5c97fb 100%);
  box-shadow: 0 24px 60px rgb(29 72 157 / 20%);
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
  margin: 17px 0 0;
  font-size: clamp(29px, 3.2vw, 42px);
  font-weight: 650;
  letter-spacing: -0.035em;
}

.welcome-card__desc {
  max-width: 560px;
  margin: 15px 0 0;
  color: rgb(255 255 255 / 68%);
  font-size: 14px;
  line-height: 1.85;
}

.welcome-card__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 34px;
  margin-top: 36px;
}

.welcome-card__meta div {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.welcome-card__meta span {
  color: rgb(255 255 255 / 48%);
  font-size: 11px;
}

.welcome-card__meta strong {
  font-size: 13px;
  font-weight: 500;
}

.welcome-card__visual {
  display: flex;
  min-height: 230px;
  align-items: center;
  justify-content: center;
}

.visual-ring {
  position: absolute;
  border: 1px solid rgb(255 255 255 / 18%);
  border-radius: 50%;
}

.visual-ring--outer {
  width: 280px;
  height: 280px;
  box-shadow:
    0 0 0 34px rgb(255 255 255 / 3%),
    0 0 0 70px rgb(255 255 255 / 2%);
}

.visual-ring--inner {
  width: 188px;
  height: 188px;
  border-color: rgb(255 255 255 / 24%);
}

.visual-core {
  position: relative;
  z-index: 1;
  display: flex;
  width: 154px;
  height: 154px;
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
  color: rgb(255 255 255 / 52%);
  font-size: 11px;
  letter-spacing: 0.08em;
}

.visual-core strong {
  max-width: 94px;
  margin-top: 8px;
  font-size: 13px;
  font-weight: 550;
  line-height: 1.55;
}

.next-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 18px;
}

.next-card {
  padding: 24px;
  border: 1px solid #e8edf4;
  border-radius: 18px;
  background: #fff;
}

.next-card__index {
  color: #a2adbb;
  font-size: 9.5px;
  font-weight: 600;
  letter-spacing: 0.14em;
}

.next-card h2 {
  margin: 13px 0 0;
  color: #263242;
  font-size: 17px;
  font-weight: 600;
}

.next-card p {
  margin: 8px 0 0;
  color: #8a96a5;
  font-size: 12.5px;
  line-height: 1.75;
}

.home-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: min(1180px, calc(100% - 40px));
  margin: auto auto 0;
  padding: 28px 0;
  color: #a4aeba;
  font-size: 11px;
}

@media (max-width: 900px) {
  .welcome-card {
    grid-template-columns: 1fr;
    min-height: 0;
  }

  .welcome-card__visual {
    display: none;
  }

  .next-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .home-header {
    padding: 15px 18px;
  }

  .home-main {
    width: calc(100% - 28px);
    padding: 20px 0;
  }

  .welcome-card {
    padding: 26px 22px;
    border-radius: 20px;
  }

  .welcome-card__meta {
    gap: 22px;
  }

  .home-footer {
    width: calc(100% - 28px);
  }
}
</style>

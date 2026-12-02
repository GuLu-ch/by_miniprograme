<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { NAlert, NButton, NForm, NFormItem, NInput } from 'naive-ui';
import type { FormInst, FormRules } from 'naive-ui';
import BrandLogo from '@/components/brand-logo/index.vue';
import { getSafeRedirect } from '@/router/guard';
import { ApiError } from '@/service/request';
import { useAuthStore } from '@/store/modules/auth';

defineOptions({
  name: 'LoginPage'
});

interface FormModel {
  account: string;
  password: string;
}

const route = useRoute();
const router = useRouter();
const authStore = useAuthStore();
const formRef = ref<FormInst | null>(null);
const errorText = ref('');
const expiredNotice = computed(() => route.query.expired === '1');

const model = reactive<FormModel>({
  account: '',
  password: ''
});

const rules: FormRules = {
  account: [
    { required: true, message: '请输入后台账号', trigger: ['input', 'blur'] },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: ['blur'] }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: ['input', 'blur'] },
    { min: 6, max: 32, message: '密码长度为 6–32 位', trigger: ['blur'] }
  ]
};

/** 登录并回到原始目标页。 */
async function handleSubmit(): Promise<void> {
  if (authStore.loginLoading) return;
  errorText.value = '';

  try {
    await formRef.value?.validate();
  } catch {
    return;
  }

  try {
    const user = await authStore.login(model.account.trim(), model.password);
    window.$message?.success(`欢迎回来，${user.name}`);
    await router.replace(getSafeRedirect(route.query.redirect));
  } catch (error) {
    errorText.value =
      error instanceof ApiError ? error.message : '登录失败，请检查网络后重试';
  }
}

const currentYear = new Date().getFullYear();
</script>

<template>
  <div class="login-page">
    <div class="login-page__glow login-page__glow--top"></div>
    <div class="login-page__glow login-page__glow--bottom"></div>

    <section class="login-shell">
      <aside class="login-intro">
        <BrandLogo light />

        <div class="login-intro__main">
          <p class="login-intro__eyebrow">CANTEEN OPERATIONS</p>
          <h1>让食堂运营<br />更简单、更清晰</h1>
          <p class="login-intro__desc">
            统一管理员工、菜单、就餐统计与健康打卡，让每一次运营决策都有数据可依。
          </p>
        </div>

        <div class="login-intro__features">
          <div class="feature-item">
            <span class="feature-item__index">01</span>
            <div>
              <strong>菜单与预约</strong>
              <p>按周排菜、导入导出、统计每日就餐人数</p>
            </div>
          </div>
          <div class="feature-item">
            <span class="feature-item__index">02</span>
            <div>
              <strong>员工与权限</strong>
              <p>部门归属、账号启停与后台角色统一管理</p>
            </div>
          </div>
          <div class="feature-item">
            <span class="feature-item__index">03</span>
            <div>
              <strong>打卡与审核</strong>
              <p>运动、任务、证书和请假记录集中处理</p>
            </div>
          </div>
        </div>

        <p class="login-intro__footer">内部管理系统 · 请使用管理员分配的账号登录</p>
      </aside>

      <main class="login-panel">
        <div class="login-panel__mobile-brand">
          <BrandLogo />
        </div>

        <div class="login-card">
          <header class="login-card__head">
            <span class="login-card__badge">ADMIN</span>
            <h2>欢迎登录</h2>
            <p>请使用后台管理员或厨师账号继续</p>
          </header>

          <NAlert v-if="expiredNotice" type="warning" :bordered="false" class="mb-5">
            登录状态已失效，请重新登录。
          </NAlert>

          <NForm
            ref="formRef"
            :model="model"
            :rules="rules"
            label-placement="top"
            size="large"
            :show-require-mark="false"
            @keyup.enter="handleSubmit"
          >
            <NFormItem label="账号" path="account">
              <NInput
                v-model:value="model.account"
                clearable
                maxlength="20"
                placeholder="请输入手机号"
                :input-props="{ autocomplete: 'username', inputmode: 'tel' }"
              />
            </NFormItem>

            <NFormItem label="密码" path="password">
              <NInput
                v-model:value="model.password"
                type="password"
                show-password-on="click"
                maxlength="32"
                placeholder="请输入密码"
                :input-props="{ autocomplete: 'current-password' }"
              />
            </NFormItem>

            <div v-if="errorText" class="login-card__error" role="alert">
              {{ errorText }}
            </div>

            <NButton
              type="primary"
              size="large"
              block
              :loading="authStore.loginLoading"
              class="mt-2"
              @click="handleSubmit"
            >
              登录管理后台
            </NButton>
          </NForm>

          <footer class="login-card__footer">
            <span>仅限内部人员使用</span>
            <span>© {{ currentYear }} 博涯</span>
          </footer>
        </div>
      </main>
    </section>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  display: flex;
  min-height: 100vh;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  padding: 28px;
  background:
    radial-gradient(circle at 12% 18%, rgb(47 111 237 / 10%), transparent 34%),
    radial-gradient(circle at 88% 82%, rgb(94 156 255 / 12%), transparent 30%),
    #f4f6fa;
}

.login-page__glow {
  position: absolute;
  border-radius: 999px;
  filter: blur(10px);
  pointer-events: none;
}

.login-page__glow--top {
  top: -160px;
  left: -120px;
  width: 420px;
  height: 420px;
  background: rgb(47 111 237 / 12%);
}

.login-page__glow--bottom {
  right: -140px;
  bottom: -180px;
  width: 460px;
  height: 460px;
  background: rgb(69 133 255 / 10%);
}

.login-shell {
  position: relative;
  z-index: 1;
  display: grid;
  width: min(1120px, 100%);
  min-height: 680px;
  grid-template-columns: minmax(0, 1.08fr) minmax(420px, 0.92fr);
  overflow: hidden;
  border: 1px solid rgb(255 255 255 / 82%);
  border-radius: 28px;
  background: #fff;
  box-shadow: 0 32px 90px rgb(30 56 100 / 16%);
}

.login-intro {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 44px 48px;
  overflow: hidden;
  background:
    linear-gradient(145deg, rgb(255 255 255 / 8%), transparent 42%),
    linear-gradient(150deg, #1c4fc1 0%, #2f6fed 52%, #4d8bf7 100%);
  color: #fff;
}

.login-intro::after {
  position: absolute;
  right: -92px;
  bottom: -132px;
  width: 360px;
  height: 360px;
  border: 1px solid rgb(255 255 255 / 18%);
  border-radius: 50%;
  box-shadow:
    0 0 0 42px rgb(255 255 255 / 5%),
    0 0 0 92px rgb(255 255 255 / 3%);
  content: '';
}

.login-intro__main {
  position: relative;
  z-index: 1;
  margin-top: 52px;
}

.login-intro__eyebrow {
  margin: 0;
  color: rgb(255 255 255 / 60%);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.24em;
}

.login-intro h1 {
  margin: 18px 0 0;
  font-size: clamp(34px, 3.1vw, 48px);
  font-weight: 650;
  letter-spacing: -0.035em;
  line-height: 1.24;
}

.login-intro__desc {
  max-width: 390px;
  margin: 20px 0 0;
  color: rgb(255 255 255 / 72%);
  font-size: 14px;
  line-height: 1.9;
}

.login-intro__features {
  position: relative;
  z-index: 1;
  display: grid;
  margin-top: 36px;
  gap: 15px;
}

.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 13px;
  padding: 13px 15px;
  border: 1px solid rgb(255 255 255 / 12%);
  border-radius: 14px;
  background: rgb(255 255 255 / 6%);
  backdrop-filter: blur(6px);
}

.feature-item__index {
  color: rgb(255 255 255 / 44%);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  line-height: 1.7;
}

.feature-item strong {
  font-size: 13px;
  font-weight: 600;
}

.feature-item p {
  margin: 4px 0 0;
  color: rgb(255 255 255 / 58%);
  font-size: 11.5px;
  line-height: 1.6;
}

.login-intro__footer {
  position: relative;
  z-index: 1;
  margin: 28px 0 0;
  color: rgb(255 255 255 / 48%);
  font-size: 11px;
  letter-spacing: 0.04em;
}

.login-panel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px clamp(34px, 5vw, 64px);
  background: rgb(255 255 255 / 97%);
}

.login-panel__mobile-brand {
  display: none;
}

.login-card {
  width: 100%;
  max-width: 380px;
}

.login-card__head {
  margin-bottom: 30px;
}

.login-card__badge {
  display: inline-flex;
  padding: 4px 9px;
  border-radius: 6px;
  background: #edf3ff;
  color: #2f6fed;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.login-card__head h2 {
  margin: 15px 0 0;
  color: #1d2735;
  font-size: 29px;
  font-weight: 650;
  letter-spacing: -0.03em;
}

.login-card__head p {
  margin: 9px 0 0;
  color: #8995a5;
  font-size: 13px;
}

.login-card__error {
  margin: -2px 0 12px;
  padding: 10px 13px;
  border: 1px solid #ffd8d8;
  border-radius: 9px;
  background: #fff6f6;
  color: #cf3b3b;
  font-size: 12.5px;
  line-height: 1.6;
}

.login-card__footer {
  display: flex;
  justify-content: space-between;
  margin-top: 34px;
  color: #a5afbd;
  font-size: 11px;
}

:deep(.n-form-item .n-form-item-label) {
  color: #526071;
  font-size: 12.5px;
  font-weight: 500;
}

:deep(.n-input) {
  --n-border-radius: 9px !important;
}

:deep(.n-input .n-input__border),
:deep(.n-input .n-input__state-border) {
  border-radius: 9px;
}

@media (max-width: 900px) {
  .login-page {
    padding: 18px;
  }

  .login-shell {
    min-height: auto;
    grid-template-columns: 1fr;
    border-radius: 22px;
  }

  .login-intro {
    display: none;
  }

  .login-panel {
    min-height: min(640px, calc(100vh - 36px));
    padding: 34px 26px;
  }

  .login-panel__mobile-brand {
    position: absolute;
    top: 28px;
    left: 26px;
    display: block;
  }

  .login-card {
    padding-top: 54px;
  }
}

@media (max-width: 420px) {
  .login-page {
    padding: 0;
    background: #fff;
  }

  .login-shell {
    width: 100%;
    min-height: 100vh;
    border: 0;
    border-radius: 0;
    box-shadow: none;
  }

  .login-panel {
    min-height: 100vh;
    padding: 28px 22px;
  }

  .login-card__head h2 {
    font-size: 26px;
  }
}
</style>

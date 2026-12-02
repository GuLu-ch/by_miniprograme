<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { NAlert, NButton, NCard, NForm, NFormItem, NInput } from 'naive-ui';
import type { FormInst, FormRules } from 'naive-ui';
import SystemLogo from '@/components/system-logo/index.vue';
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
    errorText.value = error instanceof ApiError ? error.message : '登录失败，请检查网络后重试';
  }
}

const currentYear = new Date().getFullYear();
</script>

<template>
  <div class="login-page">
    <div class="login-page__wave login-page__wave--top"></div>
    <div class="login-page__wave login-page__wave--bottom"></div>

    <NCard :bordered="false" class="login-card" content-style="padding: 0;">
      <div class="login-card__inner">
        <header class="login-brand">
          <SystemLogo :size="44" />
          <h1>博涯小程序管理后台</h1>
        </header>

        <div class="login-head">
          <h2>欢迎登录</h2>
          <p>请使用管理员或厨师账号继续</p>
        </div>

        <NAlert v-if="expiredNotice" type="warning" :bordered="false" class="login-alert">
          登录状态已失效，请重新登录。
        </NAlert>

        <NForm
          ref="formRef"
          :model="model"
          :rules="rules"
          :show-label="false"
          size="large"
          @keyup.enter="handleSubmit"
        >
          <NFormItem path="account">
            <NInput
              v-model:value="model.account"
              clearable
              maxlength="20"
              placeholder="请输入手机号"
              :input-props="{ autocomplete: 'username', inputmode: 'tel' }"
            />
          </NFormItem>

          <NFormItem path="password">
            <NInput
              v-model:value="model.password"
              type="password"
              show-password-on="click"
              maxlength="32"
              placeholder="请输入密码"
              :input-props="{ autocomplete: 'current-password' }"
            />
          </NFormItem>

          <div v-if="errorText" class="login-error" role="alert">
            {{ errorText }}
          </div>

          <NButton
            type="primary"
            size="large"
            round
            block
            :loading="authStore.loginLoading"
            class="login-submit"
            @click="handleSubmit"
          >
            登录管理后台
          </NButton>
        </NForm>

        <p class="login-tip">仅限内部人员使用，账号由管理员统一分配</p>
      </div>

      <footer class="login-footer">Copyright © {{ currentYear }} 博涯小程序管理后台</footer>
    </NCard>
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
  padding: 24px;
  background: #e9eaff;
}

.login-page__wave {
  position: absolute;
  border-radius: 44%;
  background: rgb(100 108 255 / 14%);
  pointer-events: none;
}

.login-page__wave--top {
  top: -420px;
  left: -240px;
  width: 780px;
  height: 780px;
  transform: rotate(20deg);
}

.login-page__wave--bottom {
  right: -260px;
  bottom: -460px;
  width: 860px;
  height: 860px;
  background: rgb(100 108 255 / 10%);
  transform: rotate(-16deg);
}

.login-card {
  position: relative;
  z-index: 1;
  width: 420px;
  max-width: 100%;
  border-radius: 12px !important;
  box-shadow: 0 24px 70px rgb(62 68 160 / 18%) !important;
}

.login-card__inner {
  padding: 32px 32px 24px;
}

.login-brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.login-brand h1 {
  margin: 0;
  overflow: hidden;
  color: var(--soy-primary);
  font-size: 19px;
  font-weight: 700;
  letter-spacing: 0.01em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.login-head {
  margin-top: 28px;
}

.login-head h2 {
  margin: 0;
  color: var(--soy-primary);
  font-size: 18px;
  font-weight: 500;
}

.login-head p {
  margin: 8px 0 0;
  color: var(--soy-text-muted);
  font-size: 13px;
}

.login-alert {
  margin-top: 18px;
}

.login-card :deep(.n-form) {
  margin-top: 22px;
}

.login-card :deep(.n-form-item) {
  margin-bottom: 18px;
}

.login-error {
  margin: -4px 0 14px;
  padding: 9px 12px;
  border: 1px solid #ffd8d8;
  border-radius: 6px;
  background: #fff6f6;
  color: #cf3b3b;
  font-size: 12.5px;
  line-height: 1.6;
}

.login-submit {
  height: 42px;
  margin-top: 6px;
  font-size: 15px;
}

.login-tip {
  margin: 20px 0 0;
  color: #a5afbd;
  font-size: 12px;
  text-align: center;
}

.login-footer {
  padding: 13px 16px;
  border-top: 1px solid var(--soy-border);
  background: #fafaff;
  color: #a5afbd;
  font-size: 12px;
  text-align: center;
}

@media (max-width: 480px) {
  .login-page {
    align-items: center;
    padding: 20px 16px;
    background: var(--soy-layout);
  }

  .login-page__wave {
    display: none;
  }

  .login-card {
    width: 100%;
    box-shadow: 0 8px 30px rgb(62 68 160 / 10%) !important;
  }

  .login-card__inner {
    padding: 26px 20px 20px;
  }
}
</style>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import {
  NAlert,
  NButton,
  NCard,
  NForm,
  NFormItem,
  NInput,
  NSpin,
  NSwitch
} from 'naive-ui';
import type { FormInst, FormRules } from 'naive-ui';
import PageHeader from '@/components/page-header/index.vue';
import { fetchSettings, updateSettings } from '@/service/api/canteen';

defineOptions({
  name: 'CanteenSettingsPage'
});

const TIME_PATTERN = /^([01]?\d|2[0-3]):[0-5]\d$/;
const RANGE_PATTERN = /^([01]?\d|2[0-3]):[0-5]\d-([01]?\d|2[0-3]):[0-5]\d$/;

const loading = ref(false);
const saving = ref(false);
const formRef = ref<FormInst | null>(null);

const formModel = reactive({
  deadlineTime: '20:00',
  breakfastTime: '07:00-09:00',
  lunchTime: '11:30-13:30',
  dinnerTime: '17:30-19:30',
  remindEnabled: false,
  remindTime: '19:00',
  remindTemplateId: ''
});

const formRules: FormRules = {
  deadlineTime: [
    { required: true, message: '请输入预约截止时间', trigger: 'blur' },
    {
      validator: (_rule, value: string) =>
        TIME_PATTERN.test(value) ? true : new Error('格式应为 HH:MM，如 20:00'),
      trigger: 'blur'
    }
  ],
  breakfastTime: [
    { required: true, message: '请输入早餐供应时间', trigger: 'blur' },
    {
      validator: (_rule, value: string) =>
        RANGE_PATTERN.test(value) ? true : new Error('格式应为 HH:MM-HH:MM'),
      trigger: 'blur'
    }
  ],
  lunchTime: [
    { required: true, message: '请输入午餐供应时间', trigger: 'blur' },
    {
      validator: (_rule, value: string) =>
        RANGE_PATTERN.test(value) ? true : new Error('格式应为 HH:MM-HH:MM'),
      trigger: 'blur'
    }
  ],
  dinnerTime: [
    { required: true, message: '请输入晚餐供应时间', trigger: 'blur' },
    {
      validator: (_rule, value: string) =>
        RANGE_PATTERN.test(value) ? true : new Error('格式应为 HH:MM-HH:MM'),
      trigger: 'blur'
    }
  ],
  remindTime: [
    {
      validator: (_rule, value: string) => {
        if (!formModel.remindEnabled) return true;
        return TIME_PATTERN.test(value) ? true : new Error('格式应为 HH:MM，如 19:00');
      },
      trigger: 'blur'
    }
  ]
};

const SETTING_DEFAULTS: Record<string, string> = {
  reservation_deadline_time: '20:00',
  meal_time_breakfast: '07:00-09:00',
  meal_time_lunch: '11:30-13:30',
  meal_time_dinner: '17:30-19:30',
  remind_enabled: 'false',
  remind_time: '19:00',
  remind_template_id: ''
};

/** 读取设置并填入表单。 */
async function loadSettings(): Promise<void> {
  loading.value = true;
  try {
    const items = await fetchSettings();
    const values = { ...SETTING_DEFAULTS };
    items.forEach((item) => {
      values[item.key] = item.value;
    });
    formModel.deadlineTime = values.reservation_deadline_time ?? '20:00';
    formModel.breakfastTime = values.meal_time_breakfast ?? '07:00-09:00';
    formModel.lunchTime = values.meal_time_lunch ?? '11:30-13:30';
    formModel.dinnerTime = values.meal_time_dinner ?? '17:30-19:30';
    formModel.remindEnabled = values.remind_enabled === 'true';
    formModel.remindTime = values.remind_time ?? '19:00';
    formModel.remindTemplateId = values.remind_template_id ?? '';
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

/** 保存全部食堂设置。 */
async function saveSettings(): Promise<void> {
  if (saving.value) return;

  try {
    await formRef.value?.validate();
  } catch {
    return;
  }

  saving.value = true;
  try {
    await updateSettings([
      { key: 'reservation_deadline_time', value: formModel.deadlineTime.trim() },
      { key: 'meal_time_breakfast', value: formModel.breakfastTime.trim() },
      { key: 'meal_time_lunch', value: formModel.lunchTime.trim() },
      { key: 'meal_time_dinner', value: formModel.dinnerTime.trim() },
      { key: 'remind_enabled', value: formModel.remindEnabled ? 'true' : 'false' },
      { key: 'remind_time', value: formModel.remindTime.trim() },
      { key: 'remind_template_id', value: formModel.remindTemplateId.trim() }
    ]);
    window.$message?.success('食堂设置已保存');
  } catch {
    // 请求层已统一提示
  } finally {
    saving.value = false;
  }
}

onMounted(loadSettings);
</script>

<template>
  <div class="settings-page">
    <PageHeader
      title="食堂设置"
      description="配置预约截止时间、各餐供应时间与预约提醒。设置会立即影响小程序端。"
    >
      <template #actions>
        <NButton type="primary" :loading="saving" @click="saveSettings">保存设置</NButton>
      </template>
    </PageHeader>

    <NAlert type="info" :bordered="false" class="settings-alert">
      预约截止时间按「就餐日前一天」计算，例如午餐在 12 月 2 日，截止时间为 12 月 1 日
      20:00。供应时间用于判断餐次是否结束、评价与投票是否开放。
    </NAlert>

    <NSpin :show="loading">
      <NForm ref="formRef" :model="formModel" :rules="formRules" label-placement="top" :show-require-mark="false">
        <NCard title="预约与供餐时间" :bordered="false" class="card-wrapper" size="small">
          <div class="settings-grid">
            <NFormItem label="预约截止时间" path="deadlineTime">
              <NInput v-model:value="formModel.deadlineTime" maxlength="5" placeholder="20:00" />
            </NFormItem>
            <div class="settings-grid__hint">
              格式 HH:MM，默认 20:00
            </div>
          </div>

          <div class="meal-grid">
            <NFormItem label="早餐供应时间" path="breakfastTime">
              <NInput v-model:value="formModel.breakfastTime" maxlength="11" placeholder="07:00-09:00" />
            </NFormItem>
            <NFormItem label="午餐供应时间" path="lunchTime">
              <NInput v-model:value="formModel.lunchTime" maxlength="11" placeholder="11:30-13:30" />
            </NFormItem>
            <NFormItem label="晚餐供应时间" path="dinnerTime">
              <NInput v-model:value="formModel.dinnerTime" maxlength="11" placeholder="17:30-19:30" />
            </NFormItem>
          </div>
        </NCard>

        <NCard title="预约提醒" :bordered="false" class="card-wrapper" size="small">
          <div class="remind-switch">
            <div>
              <strong>开启预约提醒</strong>
              <p>按提醒时间向未预约次日餐次的员工发送订阅消息，需要在小程序后台配置模板。</p>
            </div>
            <NSwitch v-model:value="formModel.remindEnabled" />
          </div>

          <div class="remind-grid">
            <NFormItem label="提醒时间" path="remindTime">
              <NInput
                v-model:value="formModel.remindTime"
                maxlength="5"
                :disabled="!formModel.remindEnabled"
                placeholder="19:00"
              />
            </NFormItem>
            <NFormItem label="订阅消息模板 ID" path="remindTemplateId">
              <NInput
                v-model:value="formModel.remindTemplateId"
                maxlength="100"
                :disabled="!formModel.remindEnabled"
                placeholder="选填，填写微信公众平台模板 ID"
              />
            </NFormItem>
          </div>
        </NCard>
      </NForm>
    </NSpin>

    <div class="settings-footer">
      <NButton type="primary" size="large" :loading="saving" @click="saveSettings">保存设置</NButton>
    </div>
  </div>
</template>

<style scoped>
.settings-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.settings-alert {
  border-radius: 6px;
}

.settings-page :deep(.n-form) {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.settings-grid {
  display: grid;
  grid-template-columns: minmax(220px, 320px) 1fr;
  align-items: start;
  gap: 16px;
}

.settings-grid__hint {
  padding-top: 34px;
  color: var(--soy-text-muted);
  font-size: 12px;
}

.meal-grid,
.remind-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.remind-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 16px;
}

.remind-switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 14px 16px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fafafc;
}

.remind-switch strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.remind-switch p {
  margin: 4px 0 0;
  color: var(--soy-text-muted);
  font-size: 12px;
  line-height: 1.6;
}

.settings-footer {
  display: flex;
  justify-content: flex-end;
  padding-bottom: 8px;
}

@media (max-width: 900px) {
  .settings-grid,
  .meal-grid,
  .remind-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }

  .settings-grid__hint {
    padding-top: 0;
    margin: -6px 0 12px;
  }

  .remind-switch {
    align-items: flex-start;
  }
}
</style>

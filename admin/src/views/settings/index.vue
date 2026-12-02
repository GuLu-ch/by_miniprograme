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
  NSwitch,
  NTimePicker
} from 'naive-ui';
import PageHeader from '@/components/page-header/index.vue';
import { fetchSettings, updateSettings } from '@/service/api/canteen';
import type { SettingItem } from '@/service/api/canteen';

defineOptions({
  name: 'SettingsPage'
});

interface TimeRange {
  start: number | null;
  end: number | null;
}

const MEAL_ITEMS = [
  { key: 'breakfast', label: '早餐' },
  { key: 'lunch', label: '午餐' },
  { key: 'dinner', label: '晚餐' }
] as const;

const loading = ref(false);
const saving = ref(false);

const formModel = reactive<{
  deadlineTime: number | null;
  mealTimes: Record<(typeof MEAL_ITEMS)[number]['key'], TimeRange>;
  remindEnabled: boolean;
  remindTime: number | null;
  remindTemplateId: string;
}>({
  deadlineTime: null,
  mealTimes: {
    breakfast: { start: null, end: null },
    lunch: { start: null, end: null },
    dinner: { start: null, end: null }
  },
  remindEnabled: false,
  remindTime: null,
  remindTemplateId: ''
});

/** HH:mm 转当天时间戳，供 NTimePicker 使用。 */
function hhmmToTimestamp(value?: string): number | null {
  if (!value || !value.includes(':')) return null;
  const [hourText, minuteText] = value.split(':');
  const hour = Number(hourText);
  const minute = Number(minuteText);
  if (Number.isNaN(hour) || Number.isNaN(minute)) return null;
  const date = new Date();
  date.setHours(hour, minute, 0, 0);
  return date.getTime();
}

/** 时间戳转 HH:mm。 */
function timestampToHhmm(value: number | null): string {
  if (value === null) return '';
  const date = new Date(value);
  return `${`${date.getHours()}`.padStart(2, '0')}:${`${date.getMinutes()}`.padStart(2, '0')}`;
}

function parseRange(value?: string): TimeRange {
  if (!value || !value.includes('-')) {
    return { start: null, end: null };
  }
  const [start, end] = value.split('-');
  return {
    start: hhmmToTimestamp(start?.trim()),
    end: hhmmToTimestamp(end?.trim())
  };
}

function formatRange(range: TimeRange): string {
  return `${timestampToHhmm(range.start)}-${timestampToHhmm(range.end)}`;
}

const DEFAULTS: Record<string, string> = {
  reservation_deadline_time: '20:00',
  meal_time_breakfast: '07:00-09:00',
  meal_time_lunch: '11:30-13:30',
  meal_time_dinner: '17:30-19:30',
  remind_enabled: 'false',
  remind_time: '19:00',
  remind_template_id: ''
};

/** 读取并转换系统设置。 */
async function loadSettings(): Promise<void> {
  loading.value = true;
  try {
    const items = await fetchSettings();
    const values: Record<string, string> = { ...DEFAULTS };
    items.forEach((item: SettingItem) => {
      values[item.key] = item.value;
    });

    formModel.deadlineTime = hhmmToTimestamp(values.reservation_deadline_time);
    formModel.mealTimes.breakfast = parseRange(values.meal_time_breakfast);
    formModel.mealTimes.lunch = parseRange(values.meal_time_lunch);
    formModel.mealTimes.dinner = parseRange(values.meal_time_dinner);
    formModel.remindEnabled = values.remind_enabled === 'true';
    formModel.remindTime = hhmmToTimestamp(values.remind_time);
    formModel.remindTemplateId = values.remind_template_id ?? '';
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

/** 校验时间范围并保存全部设置。 */
async function saveSettings(): Promise<void> {
  if (saving.value) return;

  if (formModel.deadlineTime === null) {
    window.$message?.warning('请选择预约截止时间');
    return;
  }

  for (const meal of MEAL_ITEMS) {
    const range = formModel.mealTimes[meal.key];
    if (range.start === null || range.end === null) {
      window.$message?.warning(`请选择${meal.label}供应时间`);
      return;
    }
    if (range.end <= range.start) {
      window.$message?.warning(`${meal.label}结束时间必须晚于开始时间`);
      return;
    }
  }

  if (formModel.remindEnabled && formModel.remindTime === null) {
    window.$message?.warning('请选择预约提醒时间');
    return;
  }

  const items: SettingItem[] = [
    {
      key: 'reservation_deadline_time',
      value: timestampToHhmm(formModel.deadlineTime)
    },
    {
      key: 'meal_time_breakfast',
      value: formatRange(formModel.mealTimes.breakfast)
    },
    {
      key: 'meal_time_lunch',
      value: formatRange(formModel.mealTimes.lunch)
    },
    {
      key: 'meal_time_dinner',
      value: formatRange(formModel.mealTimes.dinner)
    },
    {
      key: 'remind_enabled',
      value: formModel.remindEnabled ? 'true' : 'false'
    },
    {
      key: 'remind_time',
      value: timestampToHhmm(formModel.remindTime) || '19:00'
    },
    {
      key: 'remind_template_id',
      value: formModel.remindTemplateId.trim()
    }
  ];

  saving.value = true;
  try {
    await updateSettings(items);
    window.$message?.success('总体设置已保存');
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
      title="总体设置"
      description="配置预约截止时间、三餐供应时间与预约提醒，修改后会立即影响小程序端。"
    >
      <template #actions>
        <NButton secondary :disabled="loading || saving" @click="loadSettings">还原</NButton>
        <NButton type="primary" :loading="saving" @click="saveSettings">保存设置</NButton>
      </template>
    </PageHeader>

    <NAlert type="info" :bordered="false" class="settings-alert">
      预约截止时间按「就餐日前一天」计算。供应时间用于判断餐次是否结束，以及评价和投票是否开放。
    </NAlert>

    <NSpin :show="loading">
      <NForm label-placement="top" :show-require-mark="false" class="settings-form">
        <NCard title="预约规则" :bordered="false" class="card-wrapper" size="small">
          <div class="deadline-row">
            <NFormItem label="预约截止时间">
              <NTimePicker
                v-model:value="formModel.deadlineTime"
                format="HH:mm"
                :minute-step="5"
                placeholder="选择时间"
                class="time-picker"
              />
            </NFormItem>
            <p class="form-hint">
              例如午餐在 12 月 2 日，截止时间 20:00 表示 12 月 1 日 20:00 后不能再预约或取消。
            </p>
          </div>
        </NCard>

        <NCard title="供餐时间" :bordered="false" class="card-wrapper" size="small">
          <div class="meal-time-grid">
            <div v-for="meal in MEAL_ITEMS" :key="meal.key" class="meal-time-card">
              <strong>{{ meal.label }}</strong>
              <div class="time-range">
                <label class="time-field">
                  <span>开始</span>
                  <NTimePicker
                    v-model:value="formModel.mealTimes[meal.key].start"
                    format="HH:mm"
                    :minute-step="5"
                    placeholder="开始时间"
                    class="range-picker"
                  />
                </label>
                <span class="time-range__sep">至</span>
                <label class="time-field">
                  <span>结束</span>
                  <NTimePicker
                    v-model:value="formModel.mealTimes[meal.key].end"
                    format="HH:mm"
                    :minute-step="5"
                    placeholder="结束时间"
                    class="range-picker"
                  />
                </label>
              </div>
              <span class="meal-time-card__hint">员工端展示的{{ meal.label }}供应时间段</span>
            </div>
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
            <NFormItem label="提醒时间">
              <NTimePicker
                v-model:value="formModel.remindTime"
                format="HH:mm"
                :minute-step="5"
                :disabled="!formModel.remindEnabled"
                placeholder="选择时间"
                class="time-picker"
              />
            </NFormItem>
            <NFormItem label="订阅消息模板 ID">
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
      <NButton secondary :disabled="loading || saving" @click="loadSettings">还原</NButton>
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

.settings-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.deadline-row {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 8px 28px;
}

.deadline-row :deep(.n-form-item) {
  margin-bottom: 4px;
}

.form-hint {
  max-width: 560px;
  margin: 34px 0 0;
  color: var(--soy-text-muted);
  font-size: 12px;
  line-height: 1.7;
}

.time-picker {
  width: 180px;
}

.meal-time-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.meal-time-card {
  padding: 14px 16px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fafafc;
}

.meal-time-card strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.time-range {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  margin-top: 10px;
}

.time-field {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
  gap: 4px;
}

.time-field > span {
  color: var(--soy-text-muted);
  font-size: 11px;
}

.range-picker {
  width: 100%;
}

.time-range__sep {
  padding-bottom: 7px;
  color: var(--soy-text-muted);
  font-size: 12px;
}

.meal-time-card__hint {
  display: block;
  margin-top: 8px;
  color: var(--soy-text-muted);
  font-size: 11.5px;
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

.remind-grid {
  display: grid;
  grid-template-columns: 220px minmax(0, 1fr);
  gap: 16px;
  margin-top: 16px;
}

.settings-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding-bottom: 8px;
}

@media (max-width: 900px) {
  .meal-time-grid,
  .remind-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }

  .deadline-row {
    flex-direction: column;
    gap: 0;
  }

  .form-hint {
    margin: 0 0 8px;
  }

  .remind-switch {
    align-items: flex-start;
  }
}

@media (max-width: 560px) {
  .time-picker,
  .range-picker {
    width: 100%;
  }

  .time-range {
    flex-wrap: wrap;
  }

  .time-range__sep {
    display: none;
  }

  .settings-footer :deep(.n-button) {
    flex: 1;
  }
}
</style>

<script setup lang="ts">
import { nextTick, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NInputNumber,
  NModal,
  NSpin,
  NTag
} from 'naive-ui';
import type { FormInst, FormRules } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import {
  createSportType,
  deleteSportType,
  fetchSportTypes,
  updateSportType
} from '@/service/api/checkin';
import type { SportType } from '@/service/api/checkin';

defineOptions({
  name: 'CheckinSportTypesPage'
});

const loading = ref(false);
const types = ref<SportType[]>([]);

const modalVisible = ref(false);
const modalMode = ref<'create' | 'edit'>('create');
const modalSaving = ref(false);
const formRef = ref<FormInst | null>(null);
const editingId = ref<number | null>(null);
const formModel = reactive({
  name: '',
  sortOrder: 0
});

const rules: FormRules = {
  name: [
    { required: true, message: '请输入项目名称', trigger: ['input', 'blur'] },
    { max: 30, message: '项目名称不能超过 30 个字', trigger: 'blur' }
  ],
  sortOrder: [{ type: 'number', min: 0, max: 999, message: '排序值需在 0–999 之间', trigger: 'blur' }]
};

async function loadTypes(): Promise<void> {
  loading.value = true;
  try {
    types.value = await fetchSportTypes();
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

async function openModal(mode: 'create' | 'edit', item?: SportType): Promise<void> {
  modalMode.value = mode;
  editingId.value = item?.id ?? null;
  formModel.name = item?.name ?? '';
  formModel.sortOrder = item?.sortOrder ?? types.value.length * 10;
  modalVisible.value = true;
  await nextTick();
  formRef.value?.restoreValidation();
}

async function submit(): Promise<void> {
  if (modalSaving.value) return;

  try {
    await formRef.value?.validate();
  } catch {
    return;
  }

  modalSaving.value = true;
  try {
    const payload = {
      name: formModel.name.trim(),
      sortOrder: formModel.sortOrder ?? 0
    };
    if (modalMode.value === 'create') {
      await createSportType(payload);
      window.$message?.success('运动项目已新增');
    } else if (editingId.value !== null) {
      await updateSportType(editingId.value, payload);
      window.$message?.success('运动项目已更新');
    }
    modalVisible.value = false;
    await loadTypes();
  } catch {
    // 请求层已统一提示，保留弹窗供修正
  } finally {
    modalSaving.value = false;
  }
}

function remove(item: SportType): void {
  window.$dialog?.warning({
    title: '删除运动项目',
    content: `确定删除「${item.name}」吗？删除后员工端不再显示该项目，历史打卡记录仍保留。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await deleteSportType(item.id);
        window.$message?.success('运动项目已删除');
        await loadTypes();
      } catch {
        // 请求层已统一提示
      }
    }
  });
}

onMounted(loadTypes);
</script>

<template>
  <div class="sport-types-page">
    <PageHeader
      title="运动项目"
      description="维护员工运动打卡时可选择的项目；删除后历史记录仍保留。"
    >
      <template #actions>
        <NButton type="primary" @click="openModal('create')">
          <template #icon>
            <AppIcon name="plus" :size="15" />
          </template>
          新增项目
        </NButton>
      </template>
    </PageHeader>

    <NSpin :show="loading">
      <div v-if="types.length" class="type-grid">
        <article v-for="item in types" :key="item.id" class="type-card card-wrapper">
          <div class="type-card__main">
            <span class="type-card__icon">
              <AppIcon name="stats" :size="17" />
            </span>
            <div class="type-card__info">
              <strong>{{ item.name }}</strong>
              <span>排序值 {{ item.sortOrder }}</span>
            </div>
            <NTag size="small" :bordered="false" type="info">启用中</NTag>
          </div>

          <div class="type-card__actions">
            <NButton size="small" secondary @click="openModal('edit', item)">编辑</NButton>
            <NButton size="small" quaternary type="error" @click="remove(item)">删除</NButton>
          </div>
        </article>
      </div>

      <NCard v-else :bordered="false" class="card-wrapper">
        <NEmpty description="暂无运动项目" class="empty-state" />
      </NCard>
    </NSpin>

    <NModal
      v-model:show="modalVisible"
      preset="card"
      :title="modalMode === 'create' ? '新增运动项目' : '编辑运动项目'"
      :style="{ width: '420px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!modalSaving"
    >
      <NForm ref="formRef" :model="formModel" :rules="rules" label-placement="top">
        <NFormItem label="项目名称" path="name">
          <NInput v-model:value="formModel.name" maxlength="30" placeholder="如：跑步、游泳" />
        </NFormItem>
        <NFormItem label="排序值" path="sortOrder">
          <NInputNumber v-model:value="formModel.sortOrder" :min="0" :max="999" class="sort-input" />
        </NFormItem>
        <p class="form-tip">排序值越小越靠前，员工端按此顺序展示。</p>
      </NForm>

      <template #footer>
        <div class="modal-footer">
          <NButton :disabled="modalSaving" @click="modalVisible = false">取消</NButton>
          <NButton type="primary" :loading="modalSaving" @click="submit">保存</NButton>
        </div>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
.sport-types-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.type-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.type-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 16px;
  border-radius: 6px;
  background: #fff;
}

.type-card__main {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 10px;
}

.type-card__icon {
  display: inline-flex;
  width: 34px;
  height: 34px;
  flex: none;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

.type-card__info {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 2px;
}

.type-card__info strong {
  overflow: hidden;
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.type-card__info span {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.type-card__actions {
  display: flex;
  flex: none;
  gap: 4px;
}

.empty-state {
  padding: 34px 0;
}

.sort-input {
  width: 100%;
}

.form-tip {
  margin: 0;
  color: var(--soy-text-muted);
  font-size: 12px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 1100px) {
  .type-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .type-grid {
    grid-template-columns: 1fr;
  }

  .type-card {
    align-items: flex-start;
    flex-direction: column;
  }

  .type-card__actions {
    width: 100%;
  }

  .type-card__actions :deep(.n-button) {
    flex: 1;
  }

  .modal-footer :deep(.n-button) {
    flex: 1;
  }
}
</style>

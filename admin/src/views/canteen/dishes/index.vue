<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue';
import {
  NButton,
  NCard,
  NEmpty,
  NForm,
  NFormItem,
  NInput,
  NModal,
  NSelect,
  NSpin,
  NTag
} from 'naive-ui';
import type { FormInst, FormRules, SelectOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import ImageUploader from '@/components/image-uploader/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { createDish, deleteDish, fetchDishes, updateDish } from '@/service/api/canteen';
import type { Dish } from '@/service/api/canteen';

defineOptions({
  name: 'CanteenDishesPage'
});

const DEFAULT_CATEGORIES = ['荤菜', '素菜', '汤', '主食', '小吃', '饮品'];

const loading = ref(false);
const dishes = ref<Dish[]>([]);
const keyword = ref('');
const categoryFilter = ref<string | null>(null);

const categoryOptions = computed<SelectOption[]>(() => {
  const values = new Set(DEFAULT_CATEGORIES);
  dishes.value.forEach((dish) => {
    if (dish.category) values.add(dish.category);
  });
  return [...values].map((value) => ({ label: value, value }));
});

const filteredDishes = computed(() => {
  const text = keyword.value.trim();
  return dishes.value.filter((dish) => {
    const matchKeyword = !text || dish.name.includes(text);
    const matchCategory = !categoryFilter.value || dish.category === categoryFilter.value;
    return matchKeyword && matchCategory;
  });
});

/** 加载菜品库。 */
async function loadDishes(): Promise<void> {
  loading.value = true;
  try {
    dishes.value = await fetchDishes();
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

/** 新增 / 编辑弹窗 */
const modalVisible = ref(false);
const modalMode = ref<'create' | 'edit'>('create');
const editingId = ref<number | null>(null);
const saving = ref(false);
const formRef = ref<FormInst | null>(null);
const formModel = reactive<{
  name: string;
  category: string | null;
  imageUrl: string;
}>({
  name: '',
  category: null,
  imageUrl: ''
});

const formRules: FormRules = {
  name: [
    { required: true, message: '请输入菜品名称', trigger: ['input', 'blur'] },
    { max: 100, message: '菜品名称不能超过 100 个字符', trigger: 'blur' }
  ],
  category: [{ max: 30, message: '分类不能超过 30 个字符', trigger: 'blur' }]
};

async function openModal(mode: 'create' | 'edit', dish?: Dish): Promise<void> {
  modalMode.value = mode;
  editingId.value = dish?.id ?? null;
  formModel.name = dish?.name ?? '';
  formModel.category = dish?.category ?? null;
  formModel.imageUrl = dish?.imageUrl ?? '';
  modalVisible.value = true;
  await nextTick();
  formRef.value?.restoreValidation();
}

async function submitDish(): Promise<void> {
  if (saving.value) return;

  try {
    await formRef.value?.validate();
  } catch {
    return;
  }

  const payload = {
    name: formModel.name.trim(),
    category: formModel.category || null,
    imageUrl: formModel.imageUrl || null
  };

  saving.value = true;
  try {
    if (modalMode.value === 'create') {
      await createDish(payload);
      window.$message?.success('菜品已新增');
    } else if (editingId.value !== null) {
      await updateDish(editingId.value, payload);
      window.$message?.success('菜品已更新');
    }
    modalVisible.value = false;
    await loadDishes();
  } catch {
    // 请求层已统一提示
  } finally {
    saving.value = false;
  }
}

/** 删除菜品前二次确认。 */
function removeDish(dish: Dish): void {
  window.$dialog?.warning({
    title: '删除菜品',
    content: `确定删除「${dish.name}」吗？已被菜单引用或已有投票的菜品无法删除。`,
    positiveText: '删除',
    negativeText: '取消',
    onPositiveClick: async () => {
      try {
        await deleteDish(dish.id);
        window.$message?.success('菜品已删除');
        await loadDishes();
      } catch {
        // 请求层已统一提示
      }
    }
  });
}

onMounted(loadDishes);
</script>

<template>
  <div class="dishes-page">
    <PageHeader title="菜品库" description="维护菜品图片、名称与分类，供每周排菜和菜单 Excel 导入使用。">
      <template #actions>
        <NButton type="primary" @click="openModal('create')">
          <template #icon>
            <AppIcon name="plus" :size="15" />
          </template>
          新增菜品
        </NButton>
      </template>
    </PageHeader>

    <NCard :bordered="false" class="card-wrapper filter-card">
      <div class="toolbar">
        <NInput v-model:value="keyword" clearable placeholder="搜索菜品名称" class="toolbar__search">
          <template #prefix>
            <AppIcon name="search" :size="15" />
          </template>
        </NInput>

        <NSelect
          v-model:value="categoryFilter"
          :options="categoryOptions"
          clearable
          placeholder="全部分类"
          class="toolbar__select"
        />

        <span class="toolbar__count">共 {{ filteredDishes.length }} 道菜</span>

        <NButton quaternary circle title="刷新" @click="loadDishes">
          <AppIcon name="refresh" :size="16" />
        </NButton>
      </div>
    </NCard>

    <NSpin :show="loading">
      <div v-if="filteredDishes.length" class="dish-grid">
        <article v-for="dish in filteredDishes" :key="dish.id" class="dish-card card-wrapper">
          <div class="dish-card__image">
            <img v-if="dish.imageUrl" :src="dish.imageUrl" :alt="dish.name" />
            <span v-else class="dish-card__placeholder">
              <AppIcon name="dish" :size="30" />
            </span>
            <NTag size="small" :bordered="false" class="dish-card__category">
              {{ dish.category || '未分类' }}
            </NTag>
          </div>

          <div class="dish-card__body">
            <div class="dish-card__title">
              <h3>{{ dish.name }}</h3>
              <span>#{{ dish.id }}</span>
            </div>
            <div class="dish-card__actions">
              <NButton size="small" secondary @click="openModal('edit', dish)">编辑</NButton>
              <NButton size="small" quaternary type="error" @click="removeDish(dish)">删除</NButton>
            </div>
          </div>
        </article>
      </div>
      <NCard v-else :bordered="false" class="card-wrapper">
        <NEmpty description="暂无菜品，点击右上角新增" class="empty-state" />
      </NCard>
    </NSpin>

    <NModal
      v-model:show="modalVisible"
      preset="card"
      :title="modalMode === 'create' ? '新增菜品' : '编辑菜品'"
      :style="{ width: '580px', maxWidth: 'calc(100vw - 28px)' }"
      :mask-closable="!saving"
    >
      <NForm
        ref="formRef"
        :model="formModel"
        :rules="formRules"
        label-placement="top"
        :show-require-mark="false"
      >
        <NFormItem label="菜品图片" path="imageUrl">
          <ImageUploader v-model:value="formModel.imageUrl" :disabled="saving" />
        </NFormItem>

        <div class="form-grid">
          <NFormItem label="菜品名称" path="name">
            <NInput v-model:value="formModel.name" maxlength="100" placeholder="如：红烧肉" />
          </NFormItem>

          <NFormItem label="分类" path="category">
            <NSelect
              v-model:value="formModel.category"
              :options="categoryOptions"
              filterable
              tag
              clearable
              placeholder="选择或输入分类"
            />
          </NFormItem>
        </div>
      </NForm>

      <template #footer>
        <div class="modal-footer">
          <NButton :disabled="saving" @click="modalVisible = false">取消</NButton>
          <NButton type="primary" :loading="saving" @click="submitDish">
            {{ modalMode === 'create' ? '创建菜品' : '保存修改' }}
          </NButton>
        </div>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
.dishes-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.filter-card {
  padding: 0;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.toolbar__search {
  width: 260px;
}

.toolbar__select {
  width: 150px;
}

.toolbar__count {
  flex: 1;
  color: var(--soy-text-muted);
  font-size: 12px;
  text-align: right;
}

.dish-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.dish-card {
  overflow: hidden;
  border-radius: 6px;
  background: #fff;
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}

.dish-card:hover {
  box-shadow: 0 8px 22px rgb(31 34 37 / 10%) !important;
  transform: translateY(-2px);
}

.dish-card__image {
  position: relative;
  display: flex;
  width: 100%;
  aspect-ratio: 16 / 10;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: #f5f7fa;
}

.dish-card__image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.dish-card__placeholder {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #c4cad4;
}

.dish-card__category {
  position: absolute;
  top: 10px;
  right: 10px;
  background: rgb(255 255 255 / 88%);
}

.dish-card__body {
  padding: 14px 15px 15px;
}

.dish-card__title {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}

.dish-card__title h3 {
  margin: 0;
  overflow: hidden;
  color: var(--soy-text);
  font-size: 15px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dish-card__title span {
  color: #b4bbc6;
  font-size: 11px;
}

.dish-card__actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  margin-top: 12px;
}

.empty-state {
  padding: 34px 0;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 1200px) {
  .dish-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 900px) {
  .dish-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .toolbar__search,
  .toolbar__select {
    width: 100%;
  }

  .toolbar__count {
    text-align: left;
  }

  .form-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>

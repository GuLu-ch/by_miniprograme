<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { NButton, NCard, NEmpty, NModal, NSelect, NSpin, NTag } from 'naive-ui';
import type { SelectOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import CanteenWeekPicker from '@/components/canteen-week-picker/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import {
  exportMenus,
  fetchDishes,
  fetchWeeklyMenu,
  importMenus,
  saveDailyMenu
} from '@/service/api/canteen';
import type { CanteenMealType, Dish, MenuDay, WeeklyMenu } from '@/service/api/canteen';
import {
  currentMonday,
  formatFullDate,
  formatMonthDay,
  MEAL_LABELS,
  MEAL_ORDER,
  todayString,
  WEEKDAY_LABELS
} from '@/utils/date';
import { saveBlob } from '@/utils/download';

defineOptions({
  name: 'CanteenMenusPage'
});

const weekStart = ref(currentMonday());
const weekMenu = ref<WeeklyMenu | null>(null);
const dishes = ref<Dish[]>([]);
const loading = ref(false);
const exporting = ref(false);
const importing = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);

const editorVisible = ref(false);
const editorDate = ref('');
const editorMeal = ref<CanteenMealType>('lunch');
const editorMenuId = ref<number | null>(null);
const editorDishIds = ref<number[]>([]);
const saving = ref(false);

const days = computed<MenuDay[]>(() => weekMenu.value?.days ?? []);
const dishOptions = computed<SelectOption[]>(() =>
  dishes.value.map((dish) => ({
    label: dish.category ? `${dish.name}（${dish.category}）` : dish.name,
    value: dish.id
  }))
);
const scheduledCount = computed(() =>
  days.value.reduce(
    (total, day) =>
      total +
      MEAL_ORDER.filter((mealType) => Boolean(day.meals[mealType]?.dishes.length)).length,
    0
  )
);
const today = todayString();
const editorTitle = computed(() =>
  editorDate.value
    ? `${formatFullDate(editorDate.value)} · ${MEAL_LABELS[editorMeal.value]}`
    : '安排菜单'
);

/** 加载当周菜单与菜品库。 */
async function loadWeek(): Promise<void> {
  loading.value = true;
  try {
    const [menu, allDishes] = await Promise.all([
      fetchWeeklyMenu(weekStart.value),
      fetchDishes()
    ]);
    weekMenu.value = menu;
    dishes.value = allDishes;
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

watch(weekStart, loadWeek);

function dayLabel(day: MenuDay): string {
  return WEEKDAY_LABELS[day.weekday - 1] ?? `第${day.weekday}天`;
}

function dishName(dishId: number): string {
  return dishes.value.find((dish) => dish.id === dishId)?.name ?? `菜品 #${dishId}`;
}

/** 打开某一餐的排菜弹窗。 */
function openEditor(day: MenuDay, mealType: CanteenMealType): void {
  const menu = day.meals[mealType];
  editorDate.value = day.date;
  editorMeal.value = mealType;
  editorMenuId.value = menu?.menuId ?? null;
  editorDishIds.value = menu?.dishes.map((dish) => dish.id) ?? [];
  editorVisible.value = true;
}

function clearSelection(): void {
  editorDishIds.value = [];
}

function removeSelected(index: number): void {
  editorDishIds.value.splice(index, 1);
}

function moveSelected(index: number, offset: number): void {
  const nextIndex = index + offset;
  if (nextIndex < 0 || nextIndex >= editorDishIds.value.length) return;
  const [item] = editorDishIds.value.splice(index, 1);
  if (item === undefined) return;
  editorDishIds.value.splice(nextIndex, 0, item);
}

/** 保存某一餐的菜品与排序。 */
async function saveMenu(): Promise<void> {
  if (saving.value) return;

  saving.value = true;
  try {
    await saveDailyMenu(editorDate.value, editorMeal.value, editorDishIds.value);
    window.$message?.success('菜单已保存');
    editorVisible.value = false;
    await loadWeek();
  } catch {
    // 请求层已统一提示
  } finally {
    saving.value = false;
  }
}

/** 导出当前周 Excel。 */
async function handleExport(): Promise<void> {
  if (exporting.value) return;
  exporting.value = true;
  try {
    const blob = await exportMenus(weekStart.value);
    saveBlob(blob, `菜单-${weekStart.value}.xlsx`);
    window.$message?.success('菜单已导出');
  } catch {
    // downloadFile 已统一提示
  } finally {
    exporting.value = false;
  }
}

function triggerImport(): void {
  if (importing.value) return;
  fileInput.value?.click();
}

/** 导入 Excel，按日期 + 餐次整餐替换。 */
async function handleImportFile(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;

  if (!file.name.toLowerCase().endsWith('.xlsx')) {
    window.$message?.warning('请选择 .xlsx 格式的菜单文件');
    return;
  }

  importing.value = true;
  try {
    const result = await importMenus(weekStart.value, file);
    window.$message?.success(
      `导入完成：新增 ${result.created} 餐，更新 ${result.updated} 餐，跳过 ${result.skipped} 行`
    );
    await loadWeek();
  } catch {
    // 请求层已统一提示
  } finally {
    importing.value = false;
  }
}

onMounted(loadWeek);
</script>

<template>
  <div class="menus-page">
    <PageHeader
      title="菜单管理"
      description="按周安排早中晚餐，支持 Excel 导入导出；导出文件可直接修改后重新导入。"
    />

    <NCard :bordered="false" class="card-wrapper toolbar-card">
      <div class="toolbar">
        <CanteenWeekPicker v-model="weekStart" />

        <div class="toolbar__actions">
          <NButton secondary :loading="exporting" @click="handleExport">
            <template #icon>
              <AppIcon name="download" :size="15" />
            </template>
            导出当周
          </NButton>
          <NButton secondary :loading="importing" @click="triggerImport">
            <template #icon>
              <AppIcon name="upload" :size="15" />
            </template>
            导入 Excel
          </NButton>
          <input ref="fileInput" class="file-input" type="file" accept=".xlsx" @change="handleImportFile" />
        </div>
      </div>

      <div class="toolbar__summary">
        <span>本周已排 <strong>{{ scheduledCount }}</strong> / 15 餐</span>
        <span>导入时按「日期 + 餐次」整餐替换，未出现的餐次保持原样</span>
      </div>
    </NCard>

    <NSpin :show="loading">
      <div class="week-board">
        <article
          v-for="day in days"
          :key="day.date"
          class="day-column card-wrapper"
          :class="{ 'day-column--today': day.date === today }"
        >
          <header class="day-column__head">
            <div>
              <strong>{{ dayLabel(day) }}</strong>
              <span>{{ formatMonthDay(day.date) }}</span>
            </div>
            <NTag v-if="day.date === today" size="small" :bordered="false" type="info">今天</NTag>
          </header>

          <section v-for="mealType in MEAL_ORDER" :key="mealType" class="meal-block">
            <div class="meal-block__head">
              <span>{{ MEAL_LABELS[mealType] }}</span>
              <NButton text type="primary" size="small" @click="openEditor(day, mealType)">
                {{ day.meals[mealType]?.dishes.length ? '编辑' : '添加' }}
              </NButton>
            </div>

            <div v-if="day.meals[mealType]?.dishes.length" class="meal-block__dishes">
              <NTag
                v-for="dish in day.meals[mealType]?.dishes"
                :key="dish.id"
                size="small"
                :bordered="false"
              >
                {{ dish.name }}
              </NTag>
            </div>
            <p v-else class="meal-block__empty">暂无菜单</p>
          </section>
        </article>
      </div>

      <NCard v-if="!days.length" :bordered="false" class="card-wrapper">
        <NEmpty description="暂无菜单数据" class="empty-state" />
      </NCard>
    </NSpin>

    <NModal
      v-model:show="editorVisible"
      preset="card"
      :title="editorTitle"
      :style="{
        width: '660px',
        maxWidth: 'calc(100vw - 28px)',
        maxHeight: 'calc(100vh - 16px)'
      }"
      content-style="max-height: calc(100vh - 190px); overflow-y: auto;"
      :mask-closable="!saving"
    >
      <div class="editor">
        <div class="editor__section-head">
          <span>选择菜品</span>
          <span class="editor__count">已选 {{ editorDishIds.length }} 道</span>
        </div>

        <NSelect
          v-model:value="editorDishIds"
          :options="dishOptions"
          multiple
          filterable
          clearable
          :max-tag-count="3"
          placeholder="搜索并选择菜品，可多选"
        />

        <div v-if="editorDishIds.length" class="selected-list">
          <div v-for="(dishId, index) in editorDishIds" :key="dishId" class="selected-item">
            <span class="selected-item__index">{{ index + 1 }}</span>
            <strong>{{ dishName(dishId) }}</strong>
            <div class="selected-item__actions">
              <NButton
                text
                size="small"
                :disabled="index === 0"
                title="上移"
                @click="moveSelected(index, -1)"
              >
                <AppIcon name="chevron-up" :size="14" />
              </NButton>
              <NButton
                text
                size="small"
                :disabled="index === editorDishIds.length - 1"
                title="下移"
                @click="moveSelected(index, 1)"
              >
                <AppIcon name="chevron-down" :size="14" />
              </NButton>
              <NButton text size="small" type="error" @click="removeSelected(index)">移除</NButton>
            </div>
          </div>
        </div>
        <NEmpty v-else description="尚未选择菜品，保存后该餐次将清空" class="editor__empty" />

        <p class="editor__tip">菜品顺序将作为小程序端的展示顺序。已有预约的餐次不能清空。</p>
      </div>

      <template #footer>
        <div class="editor__footer">
          <NButton quaternary type="warning" :disabled="!editorDishIds.length" @click="clearSelection">
            清空选择
          </NButton>
          <div class="editor__footer-right">
            <NButton :disabled="saving" @click="editorVisible = false">取消</NButton>
            <NButton type="primary" :loading="saving" @click="saveMenu">
              {{ editorMenuId ? '保存菜单' : '创建菜单' }}
            </NButton>
          </div>
        </div>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
.menus-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.toolbar__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.toolbar__summary {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--soy-border);
  color: var(--soy-text-muted);
  font-size: 12px;
}

.toolbar__summary strong {
  color: var(--soy-primary);
  font-size: 14px;
}

.file-input {
  display: none;
}

.week-board {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.day-column {
  min-width: 0;
  border-radius: 6px;
  background: #fff;
}

.day-column--today {
  box-shadow:
    0 0 0 1px var(--soy-primary) inset,
    var(--soy-shadow-card) !important;
}

.day-column__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 13px 14px;
  border-bottom: 1px solid var(--soy-border);
}

.day-column__head div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.day-column__head strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.day-column__head span {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.meal-block {
  padding: 12px 14px;
  border-bottom: 1px solid var(--soy-border);
}

.meal-block:last-child {
  border-bottom: none;
}

.meal-block__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
  color: var(--soy-text-secondary);
  font-size: 12.5px;
  font-weight: 500;
}

.meal-block__dishes {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.meal-block__empty {
  margin: 0;
  color: #b1b8c3;
  font-size: 12px;
}

.empty-state {
  padding: 34px 0;
}

.editor__section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
  color: var(--soy-text-secondary);
  font-size: 13px;
  font-weight: 500;
}

.editor__count {
  color: var(--soy-text-muted);
  font-size: 12px;
  font-weight: 400;
}

.selected-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 14px;
}

.selected-item {
  display: flex;
  min-height: 38px;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fafafc;
}

.selected-item__index {
  display: inline-flex;
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
  font-size: 11px;
}

.selected-item strong {
  min-width: 0;
  flex: 1;
  overflow: hidden;
  color: var(--soy-text-secondary);
  font-size: 13px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.selected-item__actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 4px;
}

.editor__empty {
  padding: 22px 0;
}

.editor__tip {
  margin: 12px 0 0;
  color: var(--soy-text-muted);
  font-size: 12px;
  line-height: 1.6;
}

.editor__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.editor__footer-right {
  display: flex;
  gap: 8px;
}

@media (max-width: 1200px) {
  .week-board {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .toolbar__actions {
    width: 100%;
  }

  .toolbar__actions :deep(.n-button) {
    flex: 1;
  }

  .week-board {
    grid-template-columns: 1fr;
  }

  .editor__footer {
    align-items: stretch;
    flex-direction: column;
  }

  .editor__footer-right {
    justify-content: flex-end;
  }
}
</style>

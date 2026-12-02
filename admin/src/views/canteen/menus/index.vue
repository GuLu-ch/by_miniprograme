<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import {
  NButton,
  NCard,
  NEmpty,
  NInput,
  NModal,
  NSelect,
  NSpin
} from 'naive-ui';
import type { SelectOption } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import CanteenWeekPicker from '@/components/canteen-week-picker/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import {
  createDish,
  exportMenus,
  fetchDishes,
  fetchWeeklyMenu,
  importMenus,
  saveDailyMenu,
  updateDish
} from '@/service/api/canteen';
import type { CanteenMealType, Dish, MenuDay, WeeklyMenu } from '@/service/api/canteen';
import {
  addDays,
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

interface DishRow {
  name: string;
  category: string;
}

interface CopyItem {
  date: string;
  mealType: CanteenMealType;
  dishIds: number[];
}

const DEFAULT_CATEGORIES = ['主食', '荤菜', '素菜', '汤', '小吃', '饮品', '其他'];
const MEAL_DOTS: Record<CanteenMealType, string> = {
  breakfast: 'amber',
  lunch: 'green',
  dinner: 'violet'
};

const weekStart = ref(currentMonday());
const weekMenu = ref<WeeklyMenu | null>(null);
const dishes = ref<Dish[]>([]);
const loading = ref(false);
const exporting = ref(false);
const importing = ref(false);
const copying = ref(false);
const fileInput = ref<HTMLInputElement | null>(null);

const editorVisible = ref(false);
const editorDate = ref('');
const editorMeal = ref<CanteenMealType>('lunch');
const editorMenuId = ref<number | null>(null);
const editorRows = ref<DishRow[]>([]);
const saving = ref(false);
const customCategories = ref<string[]>([]);
const newCategoryName = ref('');

const today = todayString();

const categoryOptions = computed<SelectOption[]>(() => {
  const values = new Set(DEFAULT_CATEGORIES);
  customCategories.value.forEach((item) => values.add(item));
  dishes.value.forEach((dish) => {
    if (dish.category) values.add(dish.category);
  });
  return [...values].map((value) => ({ label: value, value }));
});

/** 固定展示 7 天，周六日标记为休息日。 */
const weekDays = computed(() =>
  Array.from({ length: 7 }, (_, index) => {
    const date = addDays(weekStart.value, index);
    return {
      date,
      weekday: index,
      isWeekend: index >= 5,
      day: weekMenu.value?.days.find((item) => item.date === date)
    };
  })
);

const scheduledCount = computed(() =>
  (weekMenu.value?.days ?? []).reduce(
    (total, day) =>
      total +
      MEAL_ORDER.filter((mealType) => Boolean(day.meals[mealType]?.dishes.length)).length,
    0
  )
);

const totalDishes = computed(() =>
  (weekMenu.value?.days ?? []).reduce(
    (total, day) =>
      total +
      MEAL_ORDER.reduce((sum, mealType) => sum + (day.meals[mealType]?.dishes.length ?? 0), 0),
    0
  )
);

const editorTitle = computed(() =>
  editorDate.value
    ? `${formatFullDate(editorDate.value)} ${MEAL_LABELS[editorMeal.value]}`
    : '安排菜单'
);

function dishesOf(day: MenuDay | undefined, mealType: CanteenMealType): Dish[] {
  return day?.meals[mealType]?.dishes ?? [];
}

/** 加载当周菜单与菜品名称映射。 */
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

function addRow(): void {
  editorRows.value.push({ name: '', category: '荤菜' });
}

function removeRow(index: number): void {
  editorRows.value.splice(index, 1);
  if (!editorRows.value.length) addRow();
}

function addCategory(): void {
  const name = newCategoryName.value.trim();
  if (!name) return;
  if (name.length > 30) {
    window.$message?.warning('分类最多 30 个字');
    return;
  }
  if (categoryOptions.value.some((item) => item.value === name)) {
    window.$message?.info(`分类「${name}」已存在`);
    newCategoryName.value = '';
    return;
  }
  customCategories.value.push(name);
  newCategoryName.value = '';
}

/** 中文输入法选词时的回车不触发添加。 */
function handleCategoryEnter(event: KeyboardEvent): void {
  if (event.isComposing) return;
  addCategory();
}

/** 打开某一餐的菜单编辑弹窗。 */
function openEditor(date: string, mealType: CanteenMealType, day?: MenuDay): void {
  const menu = day?.meals[mealType];
  editorDate.value = date;
  editorMeal.value = mealType;
  editorMenuId.value = menu?.menuId ?? null;
  editorRows.value = menu?.dishes.length
    ? menu.dishes.map((dish) => ({
        name: dish.name,
        category: dish.category || '其他'
      }))
    : [{ name: '', category: '荤菜' }];
  editorVisible.value = true;
}

/** 保存菜单时按菜名自动查找或创建菜品，不再单独维护菜品库。 */
async function saveMenu(): Promise<void> {
  if (saving.value) return;

  const parsedRows = editorRows.value
    .map((row) => ({
      name: row.name.trim(),
      category: (row.category || '其他').trim() || '其他'
    }))
    .filter((row) => row.name);

  if (!parsedRows.length) {
    window.$message?.warning('至少填写一道菜；如需清空请使用「清空该餐」');
    return;
  }

  // 同名菜只保留一次，避免重复加入菜单明细
  const uniqueRows = new Map<string, string>();
  parsedRows.forEach((row) => {
    if (!uniqueRows.has(row.name)) uniqueRows.set(row.name, row.category);
  });

  saving.value = true;
  try {
    const dishIds: number[] = [];

    for (const [name, category] of uniqueRows) {
      let dish = dishes.value.find((item) => item.name === name);
      if (!dish) {
        const created = await createDish({ name, category });
        dish = { id: created.id, name, category, imageUrl: null };
        dishes.value.push(dish);
      } else if ((dish.category || '其他') !== category) {
        await updateDish(dish.id, {
          name: dish.name,
          category,
          imageUrl: dish.imageUrl
        });
        dish.category = category;
      }
      dishIds.push(dish.id);
    }

    await saveDailyMenu(editorDate.value, editorMeal.value, dishIds);
    window.$message?.success('菜单已保存');
    editorVisible.value = false;
    await loadWeek();
  } catch {
    // 请求层已统一提示
  } finally {
    saving.value = false;
  }
}

/** 清空某一餐的菜单（已有预约时由后端拦截）。 */
function clearMenu(): void {
  if (saving.value) return;
  window.$dialog?.warning({
    title: '清空该餐菜单',
    content: '清空后小程序端该餐次将显示「暂无菜单」，已有预约时无法清空。确定继续吗？',
    positiveText: '清空',
    negativeText: '取消',
    onPositiveClick: async () => {
      saving.value = true;
      try {
        await saveDailyMenu(editorDate.value, editorMeal.value, []);
        window.$message?.success('该餐菜单已清空');
        editorVisible.value = false;
        await loadWeek();
      } catch {
        // 请求层已统一提示
      } finally {
        saving.value = false;
      }
    }
  });
}

/** 复制上周菜单到当前周，跳过本周已排餐次。 */
async function copyLastWeek(): Promise<void> {
  if (copying.value) return;
  copying.value = true;

  let items: CopyItem[] = [];
  let skipped = 0;
  try {
    const previous = await fetchWeeklyMenu(addDays(weekStart.value, -7));
    for (const previousDay of previous.days) {
      for (const mealType of MEAL_ORDER) {
        const menu = previousDay.meals[mealType];
        if (!menu?.dishes.length) continue;

        const targetDate = addDays(previousDay.date, 7);
        const targetDay = weekMenu.value?.days.find((item) => item.date === targetDate);
        if (targetDay?.meals[mealType]?.dishes.length) {
          skipped += 1;
          continue;
        }

        items.push({
          date: targetDate,
          mealType,
          dishIds: menu.dishes.map((dish) => dish.id)
        });
      }
    }
  } catch {
    copying.value = false;
    return;
  } finally {
    copying.value = false;
  }

  if (!items.length) {
    window.$message?.info('上周没有可复制的菜单，或本周对应餐次都已排好');
    return;
  }

  window.$dialog?.warning({
    title: '复制上周菜单',
    content: `将复制上周 ${items.length} 餐到本周；本周已排的 ${skipped} 餐会跳过。是否继续？`,
    positiveText: '开始复制',
    negativeText: '取消',
    onPositiveClick: async () => {
      copying.value = true;
      try {
        for (const item of items) {
          await saveDailyMenu(item.date, item.mealType, item.dishIds);
        }
        window.$message?.success(`已复制 ${items.length} 餐，跳过 ${skipped} 餐`);
        await loadWeek();
      } catch {
        // 请求层已统一提示
      } finally {
        copying.value = false;
      }
    }
  });
}

/** 导出当前周菜单；导出的文件可直接修改后重新导入。 */
async function handleExport(): Promise<void> {
  if (exporting.value) return;
  exporting.value = true;
  try {
    const blob = await exportMenus(weekStart.value);
    saveBlob(blob, `菜单模板-${weekStart.value}.xlsx`);
    window.$message?.success('菜单模板已导出');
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
      description="按周维护每天三餐，直接在菜单里填写菜名和分类；不存在的菜品会自动创建。"
    />

    <NCard :bordered="false" class="card-wrapper toolbar-card">
      <div class="toolbar">
        <CanteenWeekPicker v-model="weekStart" />

        <div class="toolbar__actions">
          <NButton secondary :loading="copying" :disabled="loading" @click="copyLastWeek">
            <template #icon>
              <AppIcon name="copy" :size="15" />
            </template>
            复制上周
          </NButton>
          <NButton secondary :loading="exporting" @click="handleExport">
            <template #icon>
              <AppIcon name="download" :size="15" />
            </template>
            导出模板
          </NButton>
          <NButton secondary :loading="importing" @click="triggerImport">
            <template #icon>
              <AppIcon name="upload" :size="15" />
            </template>
            导入菜单
          </NButton>
          <input ref="fileInput" class="file-input" type="file" accept=".xlsx" @change="handleImportFile" />
        </div>
      </div>

      <div class="toolbar__summary">
        <span>
          本周共 <strong>{{ totalDishes }}</strong> 道菜 · 已排
          <strong>{{ scheduledCount }}</strong> / 15 餐
        </span>
        <span>导入时按「日期 + 餐次」整餐替换；周六日不供餐</span>
      </div>
    </NCard>

    <NSpin :show="loading">
      <div class="board-scroll">
        <div class="week-board">
          <article
            v-for="item in weekDays"
            :key="item.date"
            class="day-column card-wrapper"
            :class="{
              'day-column--today': item.date === today,
              'day-column--weekend': item.isWeekend
            }"
          >
            <header class="day-column__head">
              <div>
                <strong>{{ WEEKDAY_LABELS[item.weekday] }}</strong>
                <span>{{ formatMonthDay(item.date) }}</span>
              </div>
              <span v-if="item.date === today" class="today-tag">今天</span>
            </header>

            <div v-if="item.isWeekend" class="weekend-body">
              <span class="weekend-dot"></span>
              休息日
            </div>

            <template v-else>
              <button
                v-for="mealType in MEAL_ORDER"
                :key="mealType"
                type="button"
                class="meal-block"
                @click="openEditor(item.date, mealType, item.day)"
              >
                <span class="meal-block__head">
                  <span class="meal-name">
                    <i class="meal-dot" :class="`meal-dot--${MEAL_DOTS[mealType]}`"></i>
                    {{ MEAL_LABELS[mealType] }}
                  </span>
                  <span class="meal-action">
                    {{ dishesOf(item.day, mealType).length ? `${dishesOf(item.day, mealType).length} 道` : '未排' }}
                    <AppIcon name="edit" :size="12" />
                  </span>
                </span>

                <span v-if="dishesOf(item.day, mealType).length" class="dish-list">
                  <span
                    v-for="dish in dishesOf(item.day, mealType)"
                    :key="dish.id"
                    class="dish-row"
                  >
                    <span class="dish-name">{{ dish.name }}</span>
                    <span class="dish-type">{{ dish.category || '其他' }}</span>
                  </span>
                </span>
                <span v-else class="dish-empty">＋ 添加菜品</span>
              </button>
            </template>
          </article>
        </div>
      </div>

      <NCard v-if="!weekMenu" :bordered="false" class="card-wrapper">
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
        <div class="editor__rows">
          <div v-for="(row, index) in editorRows" :key="index" class="editor-row">
            <span class="editor-row__index">{{ index + 1 }}</span>
            <NInput
              v-model:value="row.name"
              size="small"
              maxlength="100"
              placeholder="菜名，例如 红烧肉"
            />
            <NSelect
              v-model:value="row.category"
              :options="categoryOptions"
              size="small"
              filterable
              placeholder="分类"
              class="editor-row__category"
              :consistent-menu-width="false"
            />
            <NButton text type="error" title="删除这一行" @click="removeRow(index)">
              <AppIcon name="trash" :size="14" />
            </NButton>
          </div>
        </div>

        <div class="category-manager">
          <span class="category-manager__title">新增分类</span>
          <NInput
            v-model:value="newCategoryName"
            size="tiny"
            maxlength="30"
            class="category-manager__input"
            placeholder="如：汤品，回车添加"
            @keyup.enter="handleCategoryEnter"
          />
          <NButton size="tiny" quaternary type="primary" @click="addCategory">添加</NButton>
        </div>

        <p class="editor__hint">
          分类会作为菜品属性保存；菜名不存在时会自动加入后台菜品数据，不需要单独维护菜品库。
        </p>

        <div class="editor__extra">
          <NButton size="small" dashed @click="addRow">
            <template #icon>
              <AppIcon name="plus" :size="14" />
            </template>
            添加一道菜
          </NButton>
          <NButton
            v-if="editorMenuId"
            size="small"
            quaternary
            type="error"
            :disabled="saving"
            @click="clearMenu"
          >
            清空该餐
          </NButton>
        </div>
      </div>

      <template #footer>
        <div class="editor__footer">
          <NButton :disabled="saving" @click="editorVisible = false">取消</NButton>
          <NButton type="primary" :loading="saving" @click="saveMenu">
            {{ editorMenuId ? '保存菜单' : '创建菜单' }}
          </NButton>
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
  font-size: 13px;
}

.file-input {
  display: none;
}

.board-scroll {
  overflow-x: auto;
  padding-bottom: 2px;
}

.week-board {
  display: grid;
  min-width: 1050px;
  grid-template-columns: repeat(7, minmax(150px, 1fr));
  gap: 12px;
}

.day-column {
  display: flex;
  min-width: 0;
  flex-direction: column;
  padding: 10px 10px 11px;
  border-radius: 6px;
  background: #fff;
}

.day-column--today {
  box-shadow:
    0 0 0 1px var(--soy-primary) inset,
    var(--soy-shadow-card) !important;
}

.day-column--weekend {
  background: #fbfbfc;
}

.day-column__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 0 2px 9px;
  border-bottom: 1px solid var(--soy-border);
}

.day-column__head div {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.day-column__head strong {
  color: var(--soy-text);
  font-size: 13px;
  font-weight: 600;
}

.day-column__head span {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.today-tag {
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
  font-size: 10.5px;
  line-height: 16px;
}

.weekend-body {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 38px 0;
  color: #b6bfcb;
  font-size: 12px;
}

.weekend-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #dfe3e9;
}

.meal-block {
  display: flex;
  flex-direction: column;
  gap: 7px;
  width: 100%;
  margin-top: 8px;
  padding: 9px 9px 10px;
  border: 1px solid #f2f4f7;
  border-radius: 8px;
  background: #fcfcfd;
  text-align: left;
  cursor: pointer;
  transition:
    border-color 0.15s,
    background 0.15s;
}

.meal-block:hover {
  border-color: #e3e7ee;
  background: #f8fafc;
}

.meal-block__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.meal-name {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #333c49;
  font-size: 12px;
  font-weight: 600;
}

.meal-dot {
  width: 6px;
  height: 6px;
  flex: none;
  border-radius: 50%;
}

.meal-dot--amber {
  background: #f0a94c;
}

.meal-dot--green {
  background: #34a06a;
}

.meal-dot--violet {
  background: #7c74e8;
}

.meal-action {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: #b3bcc8;
  font-size: 10.5px;
}

.meal-block:hover .meal-action {
  color: var(--soy-text-muted);
}

.dish-list {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.dish-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 6px;
  font-size: 12px;
  line-height: 17px;
}

.dish-name {
  overflow: hidden;
  color: #2b3441;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dish-type {
  flex: none;
  color: #a3abb8;
  font-size: 10.5px;
}

.dish-empty {
  padding: 6px 0;
  color: #b6bfcb;
  font-size: 11.5px;
  text-align: center;
}

.meal-block:hover .dish-empty {
  color: var(--soy-primary);
}

.empty-state {
  padding: 34px 0;
}

.editor {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.editor__rows {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.editor-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.editor-row__index {
  width: 18px;
  flex: none;
  color: #b3bcc8;
  font-size: 11px;
  text-align: center;
}

.editor-row__category {
  width: 128px;
  flex: none;
}

.category-manager {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 2px;
  padding: 8px 10px;
  border-radius: 6px;
  background: #f7f8fa;
}

.category-manager__title {
  color: #9aa3af;
  font-size: 11.5px;
}

.category-manager__input {
  width: 160px;
}

.editor__hint {
  margin: 2px 0 0;
  color: var(--soy-text-muted);
  font-size: 11.5px;
  line-height: 1.6;
}

.editor__extra {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 2px;
}

.editor__footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 900px) {
  .board-scroll {
    overflow: visible;
  }

  .week-board {
    min-width: 0;
    grid-template-columns: 1fr;
    gap: 10px;
  }

  .day-column__head {
    padding-bottom: 7px;
  }

  .weekend-body {
    padding: 18px 0;
  }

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

  .editor-row {
    flex-wrap: wrap;
    gap: 6px;
    padding-bottom: 8px;
    border-bottom: 1px dashed var(--soy-border);
  }

  .editor-row__index {
    width: 16px;
  }

  .editor-row :deep(.n-input) {
    flex: 1 1 160px;
    min-width: 0;
  }

  .editor-row__category {
    width: 120px;
  }

  .editor__extra {
    align-items: stretch;
    flex-direction: column;
    gap: 8px;
  }

  .editor__footer :deep(.n-button) {
    flex: 1;
  }
}
</style>

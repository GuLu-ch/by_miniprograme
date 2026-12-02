<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { NCard, NEmpty, NSpin, NStatistic } from 'naive-ui';
import CanteenWeekPicker from '@/components/canteen-week-picker/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { fetchReservationStats, fetchWeeklyMenu } from '@/service/api/canteen';
import type { CanteenMealType, MenuDay, ReservationStat } from '@/service/api/canteen';
import {
  currentMonday,
  formatMonthDay,
  MEAL_LABELS,
  MEAL_ORDER,
  todayString,
  WEEKDAY_LABELS
} from '@/utils/date';

defineOptions({
  name: 'CanteenStatsPage'
});

interface MealStat {
  mealType: CanteenMealType;
  count: number;
  dishes: string[];
}

interface DayStat {
  date: string;
  weekday: number;
  total: number;
  meals: MealStat[];
}

const weekStart = ref(currentMonday());
const stats = ref<ReservationStat[]>([]);
const weekMenu = ref<MenuDay[]>([]);
const loading = ref(false);
const today = todayString();

const menuByDate = computed(() => new Map(weekMenu.value.map((day) => [day.date, day])));
const maxCount = computed(() => {
  const counts = stats.value.flatMap((stat) => MEAL_ORDER.map((mealType) => stat[mealType]));
  return Math.max(1, ...counts);
});

const days = computed<DayStat[]>(() =>
  stats.value.map((stat, index) => {
    const menuDay = menuByDate.value.get(stat.date);
    return {
      date: stat.date,
      weekday: index + 1,
      total: MEAL_ORDER.reduce((total, mealType) => total + stat[mealType], 0),
      meals: MEAL_ORDER.map((mealType) => ({
        mealType,
        count: stat[mealType],
        dishes: menuDay?.meals[mealType]?.dishes.map((dish) => dish.name) ?? []
      }))
    };
  })
);

const totalReservations = computed(() =>
  days.value.reduce((total, day) => total + day.total, 0)
);
const averagePerDay = computed(() => (totalReservations.value / 5).toFixed(1));
const busiest = computed(() => {
  const totals = MEAL_ORDER.map((mealType) => ({
    mealType,
    total: stats.value.reduce((sum, stat) => sum + stat[mealType], 0)
  })).sort((a, b) => b.total - a.total);
  const top = totals[0];
  if (!top || top.total === 0) return null;
  return { label: MEAL_LABELS[top.mealType], count: top.total };
});

function barWidth(count: number): string {
  return `${Math.round((count / maxCount.value) * 100)}%`;
}

/** 加载某周的预约统计与菜单（菜单用于展示备餐菜品）。 */
async function loadStats(): Promise<void> {
  loading.value = true;
  try {
    const [statRows, menu] = await Promise.all([
      fetchReservationStats(weekStart.value),
      fetchWeeklyMenu(weekStart.value)
    ]);
    stats.value = statRows;
    weekMenu.value = menu.days;
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

watch(weekStart, loadStats);
onMounted(loadStats);
</script>

<template>
  <div class="stats-page">
    <PageHeader
      title="就餐统计"
      description="按周查看每天早中晚的预约人数，作为备餐与排班参考。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <div class="toolbar">
        <CanteenWeekPicker v-model="weekStart" />
        <span class="toolbar__hint">统计口径：当前状态为「已预约」的就餐记录</span>
      </div>
    </NCard>

    <div class="summary-grid">
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic label="本周预约总人次" :value="totalReservations" />
      </NCard>
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic label="日均预约人次" :value="averagePerDay" />
      </NCard>
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic
          label="最高餐次"
          :value="busiest ? `${busiest.label} ${busiest.count}` : '—'"
        />
      </NCard>
    </div>

    <NSpin :show="loading">
      <div v-if="days.length" class="stats-grid">
        <article
          v-for="day in days"
          :key="day.date"
          class="day-card card-wrapper"
          :class="{ 'day-card--today': day.date === today }"
        >
          <header class="day-card__head">
            <div>
              <strong>{{ WEEKDAY_LABELS[day.weekday - 1] }}</strong>
              <span>{{ formatMonthDay(day.date) }}</span>
            </div>
            <span class="day-card__total">{{ day.total }} 人次</span>
          </header>

          <div class="day-card__meals">
            <div v-for="meal in day.meals" :key="meal.mealType" class="meal-stat">
              <div class="meal-stat__head">
                <span>{{ MEAL_LABELS[meal.mealType] }}</span>
                <strong>{{ meal.count }} 人</strong>
              </div>
              <div class="meal-stat__bar">
                <span :style="{ width: barWidth(meal.count) }"></span>
              </div>
              <p v-if="meal.dishes.length" class="meal-stat__dishes">
                {{ meal.dishes.join('、') }}
              </p>
              <p v-else class="meal-stat__empty">暂无菜单</p>
            </div>
          </div>
        </article>
      </div>

      <NCard v-else :bordered="false" class="card-wrapper">
        <NEmpty description="暂无统计数据" class="empty-state" />
      </NCard>
    </NSpin>
  </div>
</template>

<style scoped>
.stats-page {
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

.toolbar__hint {
  color: var(--soy-text-muted);
  font-size: 12px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.summary-card {
  border-radius: 6px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.day-card {
  min-width: 0;
  border-radius: 6px;
  background: #fff;
}

.day-card--today {
  box-shadow:
    0 0 0 1px var(--soy-primary) inset,
    var(--soy-shadow-card) !important;
}

.day-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 13px 14px;
  border-bottom: 1px solid var(--soy-border);
}

.day-card__head div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.day-card__head strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.day-card__head span {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.day-card__total {
  color: var(--soy-primary);
  font-size: 12px;
  font-weight: 500;
}

.day-card__meals {
  padding: 4px 14px 12px;
}

.meal-stat {
  padding: 10px 0;
  border-bottom: 1px solid var(--soy-border);
}

.meal-stat:last-child {
  border-bottom: none;
}

.meal-stat__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  color: var(--soy-text-secondary);
  font-size: 12.5px;
}

.meal-stat__head strong {
  color: var(--soy-text);
  font-size: 12.5px;
  font-weight: 500;
}

.meal-stat__bar {
  height: 6px;
  margin-top: 7px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef1f6;
}

.meal-stat__bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--soy-primary), #9ca2ff);
  transition: width 0.3s ease;
}

.meal-stat__dishes,
.meal-stat__empty {
  margin: 7px 0 0;
  overflow: hidden;
  color: var(--soy-text-muted);
  font-size: 11.5px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meal-stat__empty {
  color: #b8bec8;
}

.empty-state {
  padding: 34px 0;
}

@media (max-width: 1200px) {
  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .summary-grid,
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import {
  NCard,
  NEmpty,
  NRate,
  NSpin,
  NStatistic,
  NTabPane,
  NTabs
} from 'naive-ui';
import CanteenWeekPicker from '@/components/canteen-week-picker/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { fetchRatingStats, fetchVoteStats } from '@/service/api/canteen';
import type { CanteenMealType, RatingStat, VoteStat } from '@/service/api/canteen';
import {
  currentMonday,
  formatFullDate,
  MEAL_LABELS,
  MEAL_ORDER,
  parseDate,
  WEEKDAY_LABELS
} from '@/utils/date';

defineOptions({
  name: 'CanteenReviewsPage'
});

interface DayRatingMeal {
  mealType: CanteenMealType;
  stat: RatingStat | null;
}

interface DayRatingGroup {
  date: string;
  weekday: string;
  total: number;
  average: number | null;
  meals: DayRatingMeal[];
}

const MEAL_DOTS: Record<CanteenMealType, string> = {
  breakfast: 'amber',
  lunch: 'green',
  dinner: 'violet'
};

const weekStart = ref(currentMonday());
const activeTab = ref<'ratings' | 'votes'>('ratings');
const ratings = ref<RatingStat[]>([]);
const votes = ref<VoteStat[]>([]);
const loading = ref(false);

/** 一天一张卡片，卡片内固定展示早餐 / 午餐 / 晚餐。 */
const ratingDays = computed<DayRatingGroup[]>(() => {
  const grouped = new Map<string, RatingStat[]>();
  ratings.value.forEach((item) => {
    const list = grouped.get(item.date) ?? [];
    list.push(item);
    grouped.set(item.date, list);
  });

  return [...grouped.entries()]
    .map(([date, items]) => {
      const rated = items.filter((item) => item.ratingCount > 0);
      if (!rated.length) return null;

      let sum = 0;
      let count = 0;
      rated.forEach((item) => {
        if (item.averageRating === null) return;
        sum += item.averageRating * item.ratingCount;
        count += item.ratingCount;
      });

      const weekdayIndex = (parseDate(date).getDay() + 6) % 7;
      return {
        date,
        weekday: WEEKDAY_LABELS[weekdayIndex] ?? '—',
        total: count,
        average: count ? sum / count : null,
        meals: MEAL_ORDER.map((mealType) => ({
          mealType,
          stat: items.find((item) => item.mealType === mealType) ?? null
        }))
      };
    })
    .filter((item): item is DayRatingGroup => item !== null)
    .sort((a, b) => a.date.localeCompare(b.date));
});

const ratingTotal = computed(() =>
  ratings.value.reduce((total, item) => total + item.ratingCount, 0)
);
const lowScoreTotal = computed(() =>
  ratings.value.reduce((total, item) => total + item.lowScoreCount, 0)
);
const averageRating = computed(() => {
  const weighted = ratings.value.reduce(
    (result, item) => {
      if (!item.ratingCount || item.averageRating === null) return result;
      return {
        sum: result.sum + item.averageRating * item.ratingCount,
        count: result.count + item.ratingCount
      };
    },
    { sum: 0, count: 0 }
  );
  return weighted.count ? (weighted.sum / weighted.count).toFixed(2) : '—';
});

const voteTotal = computed(() => votes.value.reduce((total, item) => total + item.count, 0));
const maxVoteCount = computed(() => Math.max(1, ...votes.value.map((item) => item.count)));
const rankedVotes = computed(() =>
  [...votes.value].sort((a, b) => b.count - a.count)
);

function voteWidth(count: number): string {
  return `${Math.round((count / maxVoteCount.value) * 100)}%`;
}

async function loadData(): Promise<void> {
  loading.value = true;
  try {
    const [ratingRows, voteRows] = await Promise.all([
      fetchRatingStats(weekStart.value),
      fetchVoteStats(weekStart.value)
    ]);
    ratings.value = ratingRows;
    votes.value = voteRows;
  } catch {
    // 请求层已统一提示
  } finally {
    loading.value = false;
  }
}

watch(weekStart, loadData);
onMounted(loadData);
</script>

<template>
  <div class="reviews-page">
    <PageHeader
      title="评价与投票"
      description="查看每周餐次评分、低分原因与菜品投票排行，数据不包含员工身份。"
    />

    <NCard :bordered="false" class="card-wrapper">
      <div class="toolbar">
        <CanteenWeekPicker v-model="weekStart" />
        <span class="toolbar__hint">评价按餐次汇总，投票按菜品累计</span>
      </div>
    </NCard>

    <div class="summary-grid">
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic label="本周评价数" :value="ratingTotal" />
      </NCard>
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic label="平均评分" :value="averageRating" />
      </NCard>
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic label="低分评价" :value="lowScoreTotal" />
      </NCard>
      <NCard :bordered="false" class="card-wrapper summary-card">
        <NStatistic label="本周投票数" :value="voteTotal" />
      </NCard>
    </div>

    <NSpin :show="loading">
      <NCard :bordered="false" class="card-wrapper tabs-card">
        <NTabs v-model:value="activeTab" type="line" animated>
          <NTabPane name="ratings" :tab="`餐次评价（${ratingTotal}）`">
            <div v-if="ratingDays.length" class="rating-day-list">
              <article v-for="day in ratingDays" :key="day.date" class="rating-day-card">
                <header class="rating-day-head">
                  <div class="rating-day-title">
                    <strong>{{ formatFullDate(day.date) }}</strong>
                    <span>{{ day.weekday }} · 当天 {{ day.total }} 条评价</span>
                  </div>
                  <div class="rating-day-score">
                    <NRate :value="day.average ?? 0" readonly allow-half size="small" />
                    <strong>{{ day.average?.toFixed(1) ?? '—' }}</strong>
                  </div>
                </header>

                <div class="meal-grid">
                  <section
                    v-for="meal in day.meals"
                    :key="meal.mealType"
                    class="meal-rating"
                    :class="{ 'meal-rating--empty': !meal.stat || !meal.stat.ratingCount }"
                  >
                    <header class="meal-rating__head">
                      <span class="meal-rating__name">
                        <i class="meal-dot" :class="`meal-dot--${MEAL_DOTS[meal.mealType]}`"></i>
                        {{ MEAL_LABELS[meal.mealType] }}
                      </span>
                      <span v-if="meal.stat?.ratingCount" class="meal-rating__score">
                        {{ meal.stat.averageRating?.toFixed(1) }} 分 · {{ meal.stat.ratingCount }} 条
                      </span>
                      <span v-else class="meal-rating__none">暂无评价</span>
                    </header>

                    <div class="meal-rating__menu">
                      <template v-if="meal.stat && meal.stat.dishes.length">
                        <span v-for="dish in meal.stat.dishes" :key="dish" class="dish-chip">
                          {{ dish }}
                        </span>
                      </template>
                      <span v-else class="meal-rating__empty">当天这一餐没有菜单</span>
                    </div>

                    <div
                      v-if="meal.stat && meal.stat.lowScoreCount && meal.stat.reasons.length"
                      class="meal-rating__reasons"
                    >
                      <span
                        v-for="(reason, index) in meal.stat.reasons"
                        :key="index"
                        class="reason-chip"
                      >
                        <strong>{{ reason.rating }} 星</strong>
                        {{ reason.reason }}
                      </span>
                    </div>
                    <p v-else-if="meal.stat?.ratingCount" class="meal-rating__ok">
                      暂无低分评价
                    </p>
                  </section>
                </div>
              </article>
            </div>
            <NEmpty v-else description="本周暂无评价" class="empty-state" />
          </NTabPane>

          <NTabPane name="votes" :tab="`菜品投票（${voteTotal}）`">
            <div v-if="rankedVotes.length" class="vote-list">
              <div v-for="(item, index) in rankedVotes" :key="item.dishId" class="vote-item">
                <span class="vote-item__rank" :class="{ 'vote-item__rank--top': index < 3 }">
                  {{ index + 1 }}
                </span>
                <div class="vote-item__main">
                  <div class="vote-item__head">
                    <strong>{{ item.dishName }}</strong>
                    <span>{{ item.count }} 票</span>
                  </div>
                  <div class="vote-item__bar">
                    <span :style="{ width: voteWidth(item.count) }"></span>
                  </div>
                </div>
              </div>
            </div>
            <NEmpty v-else description="本周暂无投票" class="empty-state" />
          </NTabPane>
        </NTabs>
      </NCard>
    </NSpin>
  </div>
</template>

<style scoped>
.reviews-page {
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
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.summary-card {
  border-radius: 6px;
}

.tabs-card {
  padding: 0;
}

.rating-day-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.rating-day-card {
  padding: 16px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fff;
}

.rating-day-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--soy-border);
}

.rating-day-title {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 4px;
}

.rating-day-title strong {
  color: var(--soy-text);
  font-size: 15px;
  font-weight: 600;
}

.rating-day-title span {
  color: var(--soy-text-muted);
  font-size: 12px;
}

.rating-day-score {
  display: flex;
  align-items: center;
  gap: 8px;
}

.rating-day-score strong {
  color: var(--soy-primary);
  font-size: 18px;
  font-weight: 600;
}

.meal-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.meal-rating {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 10px;
  padding: 12px;
  border: 1px solid #f0f2f5;
  border-radius: 6px;
  background: #fcfcfd;
}

.meal-rating--empty {
  background: #fafafa;
}

.meal-rating__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.meal-rating__name {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--soy-text);
  font-size: 13px;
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

.meal-rating__score {
  color: var(--soy-primary);
  font-size: 12px;
  font-weight: 600;
}

.meal-rating__none {
  color: #b6bfcb;
  font-size: 11.5px;
}

.meal-rating__menu {
  display: flex;
  min-height: 44px;
  flex-wrap: wrap;
  align-content: flex-start;
  gap: 5px;
  padding: 8px;
  border-radius: 6px;
  background: #f7f9fc;
}

.dish-chip {
  display: inline-flex;
  align-items: baseline;
  padding: 2px 7px;
  border: 1px solid #e9eef5;
  border-radius: 6px;
  background: #fff;
  color: #2b3441;
  font-size: 11.5px;
}

.meal-rating__empty {
  color: #b6bfcb;
  font-size: 11.5px;
}

.meal-rating__reasons {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.reason-chip {
  padding: 3px 8px;
  border-radius: 4px;
  background: #fff3f3;
  color: #9f3a3a;
  font-size: 11.5px;
  line-height: 1.5;
}

.reason-chip strong {
  margin-right: 4px;
  font-weight: 600;
}

.meal-rating__ok {
  margin: 0;
  color: #52c41a;
  font-size: 11.5px;
}

.vote-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.vote-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
}

.vote-item__rank {
  display: inline-flex;
  width: 26px;
  height: 26px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #f1f3f6;
  color: var(--soy-text-muted);
  font-size: 12px;
  font-weight: 600;
}

.vote-item__rank--top {
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

.vote-item__main {
  min-width: 0;
  flex: 1;
}

.vote-item__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.vote-item__head strong {
  color: var(--soy-text-secondary);
  font-size: 13px;
  font-weight: 500;
}

.vote-item__head span {
  color: var(--soy-primary);
  font-size: 12px;
  font-weight: 500;
}

.vote-item__bar {
  height: 6px;
  margin-top: 7px;
  overflow: hidden;
  border-radius: 999px;
  background: #eef1f6;
}

.vote-item__bar span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--soy-primary), #9ca2ff);
  transition: width 0.3s ease;
}

.empty-state {
  padding: 34px 0;
}

@media (max-width: 1000px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .meal-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (max-width: 420px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>

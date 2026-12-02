<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import {
  NCard,
  NEmpty,
  NRate,
  NSpin,
  NStatistic,
  NTabPane,
  NTabs,
  NTag
} from 'naive-ui';
import CanteenWeekPicker from '@/components/canteen-week-picker/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { fetchRatingStats, fetchVoteStats } from '@/service/api/canteen';
import type { RatingStat, VoteStat } from '@/service/api/canteen';
import {
  currentMonday,
  formatMonthDay,
  MEAL_LABELS,
  MEAL_ORDER
} from '@/utils/date';

defineOptions({
  name: 'CanteenReviewsPage'
});

const weekStart = ref(currentMonday());
const activeTab = ref<'ratings' | 'votes'>('ratings');
const ratings = ref<RatingStat[]>([]);
const votes = ref<VoteStat[]>([]);
const loading = ref(false);

const sortedRatings = computed(() =>
  ratings.value
    .filter((item) => item.ratingCount > 0)
    .sort((a, b) => {
      if (a.date !== b.date) return a.date.localeCompare(b.date);
      return MEAL_ORDER.indexOf(a.mealType) - MEAL_ORDER.indexOf(b.mealType);
    })
);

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
            <div v-if="sortedRatings.length" class="rating-list">
              <article v-for="item in sortedRatings" :key="item.menuId" class="rating-card">
                <header class="rating-card__head">
                  <div class="rating-card__title">
                    <strong>{{ formatMonthDay(item.date) }} · {{ MEAL_LABELS[item.mealType] }}</strong>
                    <span>{{ item.dishes.join('、') || '暂无菜品' }}</span>
                  </div>
                  <div v-if="item.ratingCount" class="rating-card__score">
                    <NRate
                      :value="item.averageRating ?? 0"
                      readonly
                      allow-half
                      size="small"
                    />
                    <strong>{{ item.averageRating?.toFixed(1) }}</strong>
                    <span>{{ item.ratingCount }} 人评价</span>
                  </div>
                  <NTag v-else size="small" :bordered="false">暂无评价</NTag>
                </header>

                <div v-if="item.lowScoreCount" class="rating-card__low">
                  <span class="rating-card__low-label">低分 {{ item.lowScoreCount }} 条</span>
                  <div class="rating-card__reasons">
                    <span v-for="(reason, index) in item.reasons" :key="index" class="reason-tag">
                      <strong>{{ reason.rating }} 星</strong>
                      {{ reason.reason }}
                    </span>
                  </div>
                </div>
                <p v-else-if="item.ratingCount" class="rating-card__ok">本周暂无低分评价</p>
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

.rating-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.rating-card {
  padding: 14px 16px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fff;
}

.rating-card__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.rating-card__title {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 4px;
}

.rating-card__title strong {
  color: var(--soy-text);
  font-size: 14px;
  font-weight: 500;
}

.rating-card__title span {
  overflow: hidden;
  color: var(--soy-text-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rating-card__score {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 8px;
}

.rating-card__score strong {
  color: var(--soy-primary);
  font-size: 16px;
  font-weight: 600;
}

.rating-card__score span {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.rating-card__low {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--soy-border);
}

.rating-card__low-label {
  flex-shrink: 0;
  color: #d03050;
  font-size: 12px;
  font-weight: 500;
}

.rating-card__reasons {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.reason-tag {
  padding: 3px 8px;
  border-radius: 4px;
  background: #fff3f3;
  color: #9f3a3a;
  font-size: 11.5px;
  line-height: 1.5;
}

.reason-tag strong {
  margin-right: 4px;
  font-weight: 600;
}

.rating-card__ok {
  margin: 10px 0 0;
  color: #52c41a;
  font-size: 12px;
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
}

@media (max-width: 700px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .rating-card__title span {
    white-space: normal;
  }
}

@media (max-width: 420px) {
  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>

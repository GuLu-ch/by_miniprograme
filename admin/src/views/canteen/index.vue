<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { NCard, NStatistic, NTag } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';
import { fetchReservationStats, fetchWeeklyMenu } from '@/service/api/canteen';
import { useAuthStore } from '@/store/modules/auth';
import type { UserRole } from '@/types/auth';
import { currentMonday, formatWeekRange, MEAL_ORDER } from '@/utils/date';

defineOptions({
  name: 'CanteenPage'
});

interface CanteenModule {
  title: string;
  desc: string;
  icon: string;
  routeName: string;
  roles: UserRole[];
}

const MODULES: CanteenModule[] = [
  {
    title: '菜品库',
    desc: '维护菜品图片、名称与分类，作为排菜的基础数据。',
    icon: 'dish',
    routeName: 'canteen-dishes',
    roles: ['admin', 'chef']
  },
  {
    title: '菜单管理',
    desc: '按周安排早中晚餐，支持 Excel 导入导出。',
    icon: 'calendar',
    routeName: 'canteen-menus',
    roles: ['admin', 'chef']
  },
  {
    title: '就餐统计',
    desc: '查看每周、每天各餐的预约人数，辅助备餐。',
    icon: 'stats',
    routeName: 'canteen-stats',
    roles: ['admin', 'chef']
  },
  {
    title: '意见反馈',
    desc: '查看匿名反馈并标记处理状态。',
    icon: 'message',
    routeName: 'canteen-feedback',
    roles: ['admin', 'chef']
  },
  {
    title: '评价与投票',
    desc: '查看餐次评分、低分原因与每周菜品投票排行。',
    icon: 'star',
    routeName: 'canteen-reviews',
    roles: ['admin', 'chef']
  },
  {
    title: '心愿菜单',
    desc: '查看员工想吃的菜品并标记采纳。',
    icon: 'heart',
    routeName: 'canteen-wishes',
    roles: ['admin', 'chef']
  },
  {
    title: '食堂设置',
    desc: '配置预约截止时间、供餐时间与预约提醒。',
    icon: 'settings',
    routeName: 'canteen-settings',
    roles: ['admin']
  }
];

const router = useRouter();
const authStore = useAuthStore();
const weekStart = currentMonday();
const weekText = formatWeekRange(weekStart);
const scheduledMeals = ref<number | null>(null);
const reservationTotal = ref<number | null>(null);

const modules = computed(() => {
  const role = authStore.userInfo?.role;
  return MODULES.filter((item) => role && item.roles.includes(role));
});

/** 加载本周运营概览数据。 */
async function loadOverview(): Promise<void> {
  try {
    const [menu, stats] = await Promise.all([
      fetchWeeklyMenu(weekStart),
      fetchReservationStats(weekStart)
    ]);
    scheduledMeals.value = menu.days.reduce(
      (total, day) =>
        total + MEAL_ORDER.filter((mealType) => Boolean(day.meals[mealType]?.dishes.length)).length,
      0
    );
    reservationTotal.value = stats.reduce(
      (total, item) => total + item.breakfast + item.lunch + item.dinner,
      0
    );
  } catch {
    // 请求层已统一提示
  }
}

onMounted(loadOverview);
</script>

<template>
  <div class="canteen-page">
    <PageHeader title="食堂概览" description="管理员与厨师共用的食堂运营工作区。" />

    <NCard :bordered="false" class="card-wrapper overview-card">
      <div class="overview-card__main">
        <span class="overview-card__icon">
          <AppIcon name="canteen" :size="26" />
        </span>
        <div>
          <h3>食堂运营中心</h3>
          <p>当前查看 {{ weekText }}，可从这里进入菜品、菜单、统计与反馈管理。</p>
        </div>
      </div>

      <div class="overview-card__stats">
        <NStatistic label="本周已排餐次" :value="scheduledMeals === null ? '—' : `${scheduledMeals} / 15`" />
        <NStatistic
          label="本周预约人次"
          :value="reservationTotal === null ? '—' : reservationTotal"
        />
        <NTag :bordered="false" type="success">运营中</NTag>
      </div>
    </NCard>

    <div class="module-grid">
      <button
        v-for="item in modules"
        :key="item.routeName"
        type="button"
        class="module-card card-wrapper"
        @click="router.push({ name: item.routeName })"
      >
        <div class="module-card__head">
          <span class="module-card__icon">
            <AppIcon :name="item.icon" :size="20" />
          </span>
          <AppIcon name="arrow-right" :size="15" class="module-card__arrow" />
        </div>
        <h4>{{ item.title }}</h4>
        <p>{{ item.desc }}</p>
      </button>
    </div>
  </div>
</template>

<style scoped>
.canteen-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.overview-card :deep(.n-card-content) {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}

.overview-card__main {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 16px;
}

.overview-card__icon {
  display: inline-flex;
  width: 52px;
  height: 52px;
  flex: 0 0 52px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

.overview-card h3 {
  margin: 0;
  color: var(--soy-text);
  font-size: 17px;
  font-weight: 600;
}

.overview-card p {
  margin: 5px 0 0;
  color: var(--soy-text-muted);
  font-size: 13px;
  line-height: 1.7;
}

.overview-card__stats {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 24px;
}

.module-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 16px;
}

.module-card {
  display: flex;
  min-height: 150px;
  flex-direction: column;
  align-items: flex-start;
  padding: 18px;
  border: 1px solid var(--soy-border);
  border-radius: 6px;
  background: #fff;
  cursor: pointer;
  text-align: left;
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease,
    border-color 0.2s ease;
}

.module-card:hover {
  border-color: #cdd1ff;
  box-shadow: 0 8px 22px rgb(31 34 37 / 9%) !important;
  transform: translateY(-2px);
}

.module-card__head {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
}

.module-card__icon {
  display: inline-flex;
  width: 40px;
  height: 40px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--soy-primary-color1);
  color: var(--soy-primary);
}

.module-card__arrow {
  color: #b8bcc4;
}

.module-card h4 {
  margin: 16px 0 0;
  color: var(--soy-text);
  font-size: 16px;
  font-weight: 500;
}

.module-card p {
  margin: 8px 0 0;
  color: var(--soy-text-muted);
  font-size: 13px;
  line-height: 1.7;
}

@media (max-width: 1100px) {
  .module-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .module-grid {
    grid-template-columns: 1fr;
  }

  .overview-card :deep(.n-card-content) {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

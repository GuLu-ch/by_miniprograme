<script setup lang="ts">
import { NCard, NTag } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import PageHeader from '@/components/page-header/index.vue';

defineOptions({
  name: 'CanteenPage'
});

const modules = [
  {
    title: '菜单管理',
    desc: '按周排菜、Excel 导入导出与菜品库维护。',
    stage: '7.8–7.9',
    icon: 'calendar'
  },
  {
    title: '就餐统计',
    desc: '查看每周、每日各餐次的预约人数与备餐数据。',
    stage: '7.10',
    icon: 'canteen'
  },
  {
    title: '评价与投票',
    desc: '查看餐次评分、低分原因和每周菜品投票排行。',
    stage: '7.12',
    icon: 'check-circle'
  }
];
</script>

<template>
  <div class="canteen-page">
    <PageHeader title="食堂管理" description="管理员与厨师共用的食堂运营工作区。" />

    <NCard :bordered="false" class="card-wrapper canteen-overview">
      <div class="canteen-overview__main">
        <span class="canteen-overview__icon">
          <AppIcon name="canteen" :size="26" />
        </span>
        <div>
          <h3>食堂运营中心</h3>
          <p>管理端基础框架已完成，菜单、预约统计和评价数据将在后续阶段接入。</p>
        </div>
      </div>
      <NTag :bordered="false" type="success">基础框架已就绪</NTag>
    </NCard>

    <div class="canteen-grid">
      <NCard
        v-for="item in modules"
        :key="item.title"
        :bordered="false"
        class="module-card card-wrapper"
      >
        <div class="module-card__head">
          <span class="module-card__icon">
            <AppIcon :name="item.icon" :size="20" />
          </span>
          <NTag size="small" :bordered="false" type="info">{{ item.stage }}</NTag>
        </div>
        <h4>{{ item.title }}</h4>
        <p>{{ item.desc }}</p>
        <span class="module-card__status">待接入</span>
      </NCard>
    </div>
  </div>
</template>

<style scoped>
.canteen-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.canteen-overview {
  overflow: hidden;
}

.canteen-overview :deep(.n-card-content) {
  display: flex;
  width: 100%;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}

.canteen-overview__main {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 16px;
}

.canteen-overview__icon {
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

.canteen-overview h3 {
  margin: 0;
  color: var(--soy-text);
  font-size: 17px;
  font-weight: 600;
}

.canteen-overview p {
  margin: 5px 0 0;
  color: var(--soy-text-muted);
  font-size: 13px;
  line-height: 1.7;
}

.canteen-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.module-card {
  border-radius: 6px;
}

.module-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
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

.module-card h4 {
  margin: 16px 0 0;
  color: var(--soy-text);
  font-size: 16px;
  font-weight: 500;
}

.module-card p {
  min-height: 44px;
  margin: 8px 0 0;
  color: var(--soy-text-muted);
  font-size: 13px;
  line-height: 1.7;
}

.module-card__status {
  display: inline-flex;
  margin-top: 14px;
  color: #a2acb9;
  font-size: 12px;
}

@media (max-width: 900px) {
  .canteen-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .canteen-overview :deep(.n-card-content) {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>

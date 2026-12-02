<script setup lang="ts">
import { NCard, NTag } from 'naive-ui';
import PageHeader from '@/components/page-header/index.vue';

defineOptions({
  name: 'CanteenPage'
});

const modules = [
  {
    title: '菜单管理',
    desc: '按周排菜、Excel 导入导出与菜品库维护。',
    stage: '7.8–7.9'
  },
  {
    title: '就餐统计',
    desc: '查看每周、每日各餐次的预约人数与备餐数据。',
    stage: '7.10'
  },
  {
    title: '评价与投票',
    desc: '查看餐次评分、低分原因和每周菜品投票排行。',
    stage: '7.12'
  }
];
</script>

<template>
  <div class="canteen-page">
    <PageHeader title="食堂管理" description="管理员与厨师共用的食堂运营工作区。" />

    <section class="canteen-hero">
      <div>
        <span class="canteen-hero__eyebrow">CANTEEN WORKSPACE</span>
        <h3>食堂运营中心</h3>
        <p>当前已完成管理端基础框架。菜单、预约统计和评价数据将在后续阶段接入。</p>
      </div>
      <div class="canteen-hero__badge">
        <span></span>
        <strong>基础框架已就绪</strong>
      </div>
    </section>

    <div class="canteen-grid">
      <NCard v-for="item in modules" :key="item.title" :bordered="false" class="module-card">
        <div class="module-card__head">
          <h4>{{ item.title }}</h4>
          <NTag size="small" :bordered="false" type="info">{{ item.stage }}</NTag>
        </div>
        <p>{{ item.desc }}</p>
        <span class="module-card__status">待接入</span>
      </NCard>
    </div>
  </div>
</template>

<style scoped>
.canteen-hero {
  position: relative;
  display: flex;
  min-height: 190px;
  align-items: center;
  justify-content: space-between;
  overflow: hidden;
  padding: clamp(26px, 4vw, 42px);
  border-radius: 20px;
  background:
    radial-gradient(circle at 88% 20%, rgb(255 255 255 / 14%), transparent 28%),
    linear-gradient(140deg, #173f9c, #2f6fed 60%, #5b95fb);
  color: #fff;
  box-shadow: 0 16px 36px rgb(41 90 184 / 16%);
}

.canteen-hero::after {
  position: absolute;
  right: -70px;
  bottom: -140px;
  width: 300px;
  height: 300px;
  border: 1px solid rgb(255 255 255 / 15%);
  border-radius: 50%;
  box-shadow: 0 0 0 42px rgb(255 255 255 / 4%);
  content: '';
}

.canteen-hero__eyebrow {
  color: rgb(255 255 255 / 50%);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.18em;
}

.canteen-hero h3 {
  margin: 12px 0 0;
  font-size: clamp(25px, 3vw, 34px);
  font-weight: 650;
  letter-spacing: -0.03em;
}

.canteen-hero p {
  max-width: 500px;
  margin: 10px 0 0;
  color: rgb(255 255 255 / 66%);
  font-size: 13px;
  line-height: 1.75;
}

.canteen-hero__badge {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 9px 13px;
  border: 1px solid rgb(255 255 255 / 14%);
  border-radius: 10px;
  background: rgb(255 255 255 / 8%);
  color: rgb(255 255 255 / 82%);
  font-size: 11.5px;
  backdrop-filter: blur(6px);
}

.canteen-hero__badge span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #74f0ac;
}

.canteen-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  margin-top: 16px;
}

.module-card {
  border-radius: 16px;
}

.module-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.module-card h4 {
  margin: 0;
  color: #2b3849;
  font-size: 15px;
  font-weight: 600;
}

.module-card p {
  min-height: 44px;
  margin: 12px 0 0;
  color: #8d98a7;
  font-size: 12px;
  line-height: 1.75;
}

.module-card__status {
  display: inline-flex;
  margin-top: 16px;
  color: #a2acb9;
  font-size: 11px;
}

@media (max-width: 760px) {
  .canteen-hero {
    align-items: flex-start;
    flex-direction: column;
    gap: 20px;
  }

  .canteen-hero__badge {
    align-self: flex-start;
  }

  .canteen-grid {
    grid-template-columns: 1fr;
  }
}
</style>

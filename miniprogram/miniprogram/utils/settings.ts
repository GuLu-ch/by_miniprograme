/**
 * settings.ts —— 系统设置缓存
 * 预约截止时间、三餐供应时间由后台配置，前端读取后缓存，避免每页重复请求。
 */

import { getSettings } from '../api/user';

/** 设置缓存：key -> value */
let cache: Record<string, string> | null = null;
let cachedAt = 0;
/** 缓存有效期：5 分钟，后台调整供餐时间后可自动刷新 */
const CACHE_TTL = 5 * 60 * 1000;

/** 餐次默认供应时间（后台未配置时使用） */
export const DEFAULT_MEAL_TIMES: Record<string, string> = {
  breakfast: '07:00-09:00',
  lunch: '11:30-13:30',
  dinner: '17:30-19:30',
};

/** 加载设置（已缓存则直接返回） */
export const ensureSettings = async (force = false): Promise<Record<string, string>> => {
  if (cache && !force && Date.now() - cachedAt < CACHE_TTL) return cache;
  try {
    const list = await getSettings();
    cache = {};
    list.forEach((item) => {
      cache![item.key] = item.value;
    });
    cachedAt = Date.now();
  } catch {
    // 请求失败不缓存空结果，下次进入页面会重新尝试
    cache = null;
  }
  return cache ?? {};
};

/** 读取某个设置项 */
export const getSetting = (key: string, fallback = ''): string => {
  return cache?.[key] ?? fallback;
};

/** 读取某餐次的供应时间 */
export const getMealTime = (mealType: string): string => {
  return cache?.[`meal_time_${mealType}`] ?? DEFAULT_MEAL_TIMES[mealType] ?? '';
};

/** 清空缓存（退出登录时调用） */
export const clearSettingsCache = (): void => {
  cache = null;
  cachedAt = 0;
};

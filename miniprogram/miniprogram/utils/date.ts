/**
 * date.ts —— 日期与周计算工具
 * 食堂只在工作日供餐，本文件统一处理「周末跳到下周一」「ISO 周标识」等逻辑。
 */

/** 周一到周五的中文简称 */
export const WEEKDAY_NAMES = ['一', '二', '三', '四', '五', '六', '日'] as const;

/** 把日期格式化为 YYYY-MM-DD */
export const formatDate = (date: Date): string => {
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, '0');
  const day = `${date.getDate()}`.padStart(2, '0');
  return `${year}-${month}-${day}`;
};

/** 把 YYYY-MM-DD 解析为 Date（按本地时区，避免 UTC 偏移） */
export const parseDate = (value: string): Date => {
  const [year, month, day] = value.split('-').map(Number);
  return new Date(year, month - 1, day);
};

/** 是否周末（周六 / 周日） */
export const isWeekend = (date: Date): boolean => {
  const day = date.getDay();
  return day === 0 || day === 6;
};

/** 获取某个日期所在周的周一 */
export const getMonday = (date: Date): Date => {
  const result = new Date(date);
  const offset = (result.getDay() + 6) % 7;
  result.setDate(result.getDate() - offset);
  result.setHours(0, 0, 0, 0);
  return result;
};

/** 获取某周的工作日（周一到周五）日期列表 */
export const getWeekdays = (monday: Date): Date[] => {
  return Array.from({ length: 5 }, (_, index) => {
    const day = new Date(monday);
    day.setDate(day.getDate() + index);
    return day;
  });
};

/** 下一个供餐日：周一到周四为次日，周五 / 周末为下周一 */
export const getNextMealDate = (today: Date): Date => {
  const day = today.getDay();
  const offset = day === 5 ? 3 : day === 6 ? 2 : day === 0 ? 1 : 1;
  const result = new Date(today);
  result.setDate(result.getDate() + offset);
  return result;
};

/** 格式化为 MM-DD */
export const formatMonthDay = (date: Date): string => {
  return `${`${date.getMonth() + 1}`.padStart(2, '0')}-${`${date.getDate()}`.padStart(2, '0')}`;
};

/** 格式化为 YYYY-MM */
export const formatYearMonth = (date: Date): string => {
  return `${date.getFullYear()}-${`${date.getMonth() + 1}`.padStart(2, '0')}`;
};

/** 格式化为「12月01日」 */
export const formatMonthDayCN = (date: Date): string => {
  return `${date.getMonth() + 1}月${`${date.getDate()}`.padStart(2, '0')}日`;
};

/** 周几中文，如「周一」 */
export const weekdayCN = (date: Date): string => {
  return `周${WEEKDAY_NAMES[(date.getDay() + 6) % 7]}`;
};

/** 周几短名，如「一」 */
export const weekdayShortCN = (date: Date): string => {
  return WEEKDAY_NAMES[(date.getDay() + 6) % 7];
};

/** 由 YYYY-MM-DD 字符串得到「12月01日 周一」 */
export const formatDateLabel = (value: string): string => {
  const date = parseDate(value);
  return `${formatMonthDayCN(date)} ${weekdayCN(date)}`;
};

/** 餐次中文名 */
export const MEAL_NAMES: Record<string, string> = {
  breakfast: '早餐',
  lunch: '午餐',
  dinner: '晚餐',
};

/** 餐次供应时间（仅用于展示） */
export const MEAL_TIMES: Record<string, string> = {
  breakfast: '07:00 - 09:00',
  lunch: '11:30 - 13:30',
  dinner: '17:30 - 19:30',
};

/**
 * 解析后端日期时间 `YYYY-MM-DD HH:mm:ss`。
 * 部分 iOS WebView 不支持空格分隔格式，因此按字段手动构造 Date。
 */
export const parseDateTime = (value: string): Date => {
  const [datePart = '', timePart = '00:00:00'] = value.trim().split(/\s+/);
  const [year, month, day] = datePart.split('-').map(Number);
  const [hour = 0, minute = 0, second = 0] = timePart.split(':').map(Number);
  return new Date(year, (month || 1) - 1, day || 1, hour, minute, second);
};

/** 格式化为「20:00」 */
export const formatTimeHM = (value: string): string => {
  const date = parseDateTime(value);
  if (Number.isNaN(date.getTime())) return value;
  return `${`${date.getHours()}`.padStart(2, '0')}:${`${date.getMinutes()}`.padStart(2, '0')}`;
};

/** 格式化为「2026-11-30 20:00」 */
export const formatDateTime = (value: string): string => {
  const date = parseDateTime(value);
  if (Number.isNaN(date.getTime())) return value;
  return `${formatDate(date)} ${formatTimeHM(value)}`;
};
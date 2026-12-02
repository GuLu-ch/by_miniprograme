/** 管理端日期工具：统一使用本地时区的 YYYY-MM-DD 字符串。 */

export const WEEKDAY_LABELS = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'] as const;

export const MEAL_LABELS = {
  breakfast: '早餐',
  lunch: '午餐',
  dinner: '晚餐'
} as const;

export type CanteenMealType = keyof typeof MEAL_LABELS;

export const MEAL_ORDER: CanteenMealType[] = ['breakfast', 'lunch', 'dinner'];

/** 本地日期转 YYYY-MM-DD。 */
export function toDateString(date: Date): string {
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, '0');
  const day = `${date.getDate()}`.padStart(2, '0');
  return `${year}-${month}-${day}`;
}

/** YYYY-MM-DD 转本地日期，避免按 UTC 解析产生偏移。 */
export function parseDate(value: string): Date {
  const [year = 1970, month = 1, day = 1] = value.split('-').map(Number);
  return new Date(year, month - 1, day);
}

export function todayString(): string {
  return toDateString(new Date());
}

/** 任意日期归一到所在周的周一。 */
export function mondayOf(value: string): string {
  const date = parseDate(value);
  const weekday = date.getDay();
  const offset = weekday === 0 ? -6 : 1 - weekday;
  date.setDate(date.getDate() + offset);
  return toDateString(date);
}

/** 当前周的周一。 */
export function currentMonday(): string {
  return mondayOf(todayString());
}

export function addDays(value: string, days: number): string {
  const date = parseDate(value);
  date.setDate(date.getDate() + days);
  return toDateString(date);
}

/** 周一日期对应的周五日期。 */
export function fridayOf(monday: string): string {
  return addDays(monday, 4);
}

/** 12月2日 */
export function formatMonthDay(value: string): string {
  const date = parseDate(value);
  return `${date.getMonth() + 1}月${date.getDate()}日`;
}

/** 2026年12月2日 */
export function formatFullDate(value: string): string {
  const date = parseDate(value);
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`;
}

/** 12月2日 - 12月6日 */
export function formatWeekRange(monday: string): string {
  return `${formatMonthDay(monday)} - ${formatMonthDay(fridayOf(monday))}`;
}

/** 后端时间字符串只展示到分钟。 */
export function formatDateTimeText(value?: string): string {
  return value ? value.slice(0, 16) : '—';
}

export function isCurrentWeek(monday: string): boolean {
  return monday === currentMonday();
}

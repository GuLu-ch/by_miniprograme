/**
 * validate.ts —— 校验工具
 * 页面中只做展示，校验规则集中在此，便于统一维护。
 */

/** 中国大陆手机号：11 位，1 开头，第二位 3–9 */
const PHONE_REGEXP = /^1[3-9]\d{9}$/;

/** 是否为合法手机号 */
export const isValidPhone = (phone: string): boolean => PHONE_REGEXP.test(phone);

/** 去掉字符串首尾空格，并把连续空白压缩为一个空格 */
export const normalizeText = (text: string): string => text.trim().replace(/\s+/g, ' ');

/** 统计去除首尾空格后的字数（用于文本域长度校验） */
export const countText = (text: string): number => text.trim().length;

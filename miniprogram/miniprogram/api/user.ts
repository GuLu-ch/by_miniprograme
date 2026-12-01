/**
 * api/user.ts —— 用户接口
 * 对应 doc/API接口文档.md 第 3 节（员工侧）。
 */

import { get, put } from '../utils/request';
import type { TastePreference, Gender } from '../types/index';

/** 我的口味偏好 */
export const getMyTaste = (): Promise<TastePreference> => get<TastePreference>('/users/me/taste');

/** 绑定个人信息（首次登录） */
export const updateProfile = (gender: Gender, avatarUrl?: string): Promise<void> =>
  put<void>('/users/me/profile', { gender, avatarUrl });

/** 单独更新头像，不修改性别 */
export const updateAvatar = (avatarUrl: string): Promise<void> =>
  put<void>('/users/me/avatar', { avatarUrl });

/** 获取系统设置中的预约截止时间 */
export const getReservationDeadline = (): Promise<string> =>
  get<{ key: string; value: string }[]>('/settings').then(
    (list) => list.find((item) => item.key === 'reservation_deadline_time')?.value ?? '20:00'
  );

/** 系统设置项 */
export interface SettingItem {
  key: string;
  value: string;
}

/** 读取系统设置（员工可见项：截止时间、三餐时间） */
export const getSettings = (): Promise<SettingItem[]> => get<SettingItem[]>('/settings');

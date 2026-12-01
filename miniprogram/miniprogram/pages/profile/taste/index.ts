import { restartAnim } from '../../../utils/animate';
/**
 * pages/profile/taste/index.ts —— 口味偏好设置
 * 常用标签多选 + 自定义标签输入，保存到 PUT /users/me/taste。
 */

import { getMyTaste, saveMyTaste } from '../../../api/canteen';
import { success } from '../../../utils/toast';
import type { DetailEvent } from '../../../types/index';

/** 常用口味偏好标签 */
const PREFERENCE_PRESETS = ['口味清淡', '无辣不欢', '微辣', '喜酸', '喜甜', '爱吃面食', '爱吃海鲜', '低油低盐'];

/** 常见忌口标签 */
const TABOO_PRESETS = ['香菜', '海鲜过敏', '花生过敏', '不吃牛肉', '不吃羊肉', '不吃内脏', '乳糖不耐受', '葱蒜'];

/** 合并预设与自定义标签，去重 */
const mergeTags = (presets: string[], saved: string[]): { name: string; checked: boolean }[] => {
  const savedSet = new Set(saved);
  const items = presets.map((name) => ({ name, checked: savedSet.has(name) }));
  // 用户自定义的标签追加在后面
  saved
    .filter((tag) => !presets.includes(tag))
    .forEach((tag) => items.push({ name: tag, checked: true }));
  return items;
};

Page({
  data: {
    animOn: false,
    loading: true,
    preferenceItems: [] as { name: string; checked: boolean }[],
    tabooItems: [] as { name: string; checked: boolean }[],
    /** 自定义输入 */
    preferenceInput: '',
    tabooInput: '',
    preferencePresets: PREFERENCE_PRESETS,
    tabooPresets: TABOO_PRESETS,
    dirty: false,
    saving: false,
  },

  onShow() {
    restartAnim(this);
    this.loadTaste();
  },

  /** 加载已保存的偏好 */
  async loadTaste() {
    this.setData({ loading: true });
    try {
      const taste = await getMyTaste();
      this.setData({
        preferenceItems: mergeTags(PREFERENCE_PRESETS, taste.preference),
        tabooItems: mergeTags(TABOO_PRESETS, taste.taboo),
        dirty: false,
        loading: false,
      });
    } catch (err) {
      console.warn('加载口味偏好失败', err);
      this.setData({ loading: false });
    }
  },

  /** 切换标签 */
  onToggle(event: WechatMiniprogram.TouchEvent) {
    const { group, index } = event.currentTarget.dataset as { group: string; index: number };
    const key = group === 'preference' ? 'preferenceItems' : 'tabooItems';
    const items = this.data[key];
    if (!items[index]) return;
    this.setData({
      [`${key}[${index}].checked`]: !items[index].checked,
      dirty: true,
    });
  },

  /** 自定义标签输入 */
  onPreferenceInput(event: DetailEvent<string>) {
    this.setData({ preferenceInput: event.detail ?? '' });
  },

  onTabooInput(event: DetailEvent<string>) {
    this.setData({ tabooInput: event.detail ?? '' });
  },

  /** 添加自定义偏好 */
  onAddPreference() {
    this.addTag('preference');
  },

  /** 添加自定义忌口 */
  onAddTaboo() {
    this.addTag('taboo');
  },

  /** 添加自定义标签 */
  addTag(kind: 'preference' | 'taboo') {
    const isPreference = kind === 'preference';
    const inputKey = isPreference ? 'preferenceInput' : 'tabooInput';
    const itemsKey = isPreference ? 'preferenceItems' : 'tabooItems';
    const value = String(this.data[inputKey] ?? '').trim();

    if (!value) {
      wx.showToast({ title: '请先输入内容', icon: 'none' });
      return;
    }
    if (value.length > 12) {
      wx.showToast({ title: '标签最长 12 字', icon: 'none' });
      return;
    }
    // 后端以逗号分隔存储，标签内不能含逗号
    if (/[,，]/.test(value)) {
      wx.showToast({ title: '标签不能包含逗号', icon: 'none' });
      return;
    }

    const items = this.data[itemsKey] as { name: string; checked: boolean }[];
    if (items.some((item) => item.name === value)) {
      wx.showToast({ title: '标签已存在', icon: 'none' });
      return;
    }

    this.setData({
      [itemsKey]: [...items, { name: value, checked: true }],
      [inputKey]: '',
      dirty: true,
    });
    wx.showToast({ title: '已添加', icon: 'none' });
  },

  /** 保存 */
  async onSave() {
    if (!this.data.dirty || this.data.saving) return;

    const preference = this.data.preferenceItems.filter((item) => item.checked).map((item) => item.name);
    const taboo = this.data.tabooItems.filter((item) => item.checked).map((item) => item.name);

    this.setData({ saving: true });
    try {
      await saveMyTaste(preference, taboo);
      success('保存成功');
      this.setData({ dirty: false });
      setTimeout(() => wx.navigateBack(), 600);
    } catch (err) {
      console.warn('保存口味偏好失败', err);
    } finally {
      this.setData({ saving: false });
    }
  },
});

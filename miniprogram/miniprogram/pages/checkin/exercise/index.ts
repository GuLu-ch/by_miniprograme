import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/exercise/index.ts —— 运动打卡
 * 支持项目 / 日期 / 时间段（开始-结束小时）/ 卡路里或里程 / 图片；女性员工可申请每月一周请假。
 */

import {
  getExerciseTasks,
  getMyExerciseCheckins,
  getSportTypes,
  submitExerciseCheckin,
  submitLeave,
  type ExerciseTask,
} from '../../../api/checkin';
import { getUser } from '../../../utils/auth';
import { error as toastError, success } from '../../../utils/toast';
import { formatDate, formatMonthDay, getMonday } from '../../../utils/date';
import type { DetailEvent } from '../../../types/index';

/** 开始时间可选小时：0–23 */
const START_HOURS = Array.from({ length: 24 }, (_, index) => `${index} 点`);


/** 生成结束时间可选小时：开始时间 + 1 至 24 */
const buildEndHours = (startHour: number): string[] =>
  Array.from({ length: 24 - startHour }, (_, index) => `${startHour + 1 + index} 点`);

Page({
  data: {
    animOn: false,
    loading: true,
    currentTask: null as ExerciseTask | null,
    weekCount: 0,
    progress: 0,

    /** 运动项目（后台配置） */
    sportColumns: [] as string[],
    noSportTypes: false,
    sportIndex: 0,
    showSport: false,

    /** 日期 */
    dateText: '',
    checkinDate: '',
    showDate: false,
    dateValue: Date.now(),
    minDate: Date.now(),
    maxDate: Date.now(),

    /** 时间段：开始/结束小时（整数） */
    startHour: 18,
    endHour: 19,
    startColumns: START_HOURS,
    endColumns: buildEndHours(18),
    showStart: false,
    showEnd: false,

    /** 卡路里与里程 */
    calories: 0,
    distance: '',

    /** 图片 */
    imageUrls: [] as string[],
    uploading: false,

    submitting: false,

    /** 请假 */
    isFemale: false,
    showLeave: false,
    leaveStartText: '',
    leaveEndText: '',
    leaveStart: '',
    leaveEnd: '',
    showLeaveDate: false,
    leaveDateValue: Date.now(),
    leaveSubmitting: false,
  },


  onLoad() {
    const user = getUser();
    const today = new Date();
    const monthStart = new Date(today.getFullYear(), today.getMonth(), 1);

    this.setData({
      isFemale: user?.gender === 'female',
      checkinDate: formatDate(today),
      dateText: formatDate(today),
      dateValue: today.getTime(),
      minDate: monthStart.getTime(),
      maxDate: today.getTime(),
      leaveDateValue: today.getTime(),
    });

    this.loadSportTypes();
    this.loadTask();
  },

  onShow() {
    restartAnim(this);
    this.loadTask();
  },

  /** 加载后台配置的运动项目 */
  async loadSportTypes() {
    try {
      const types = await getSportTypes();
      this.setData({
        sportColumns: types.map((item) => item.name),
        noSportTypes: types.length === 0,
      });
    } catch (err) {
      console.warn('加载运动项目失败', err);
      this.setData({ noSportTypes: true });
    }
  },

  /** 加载本周任务与打卡次数 */
  async loadTask() {
    this.setData({ loading: true });
    try {
      const weekStart = formatDate(getMonday(new Date()));
      const [tasks, checkins] = await Promise.all([
        getExerciseTasks(weekStart),
        getMyExerciseCheckins(1, 50),
      ]);
      const currentTask = tasks.length > 0 ? tasks[0] : null;

      const today = new Date();
      const monday = new Date(today);
      monday.setDate(today.getDate() - ((today.getDay() + 6) % 7));
      const start = formatDate(monday);
      const endDate = new Date(monday);
      endDate.setDate(monday.getDate() + 6);
      const end = formatDate(endDate);
      const weekCount = checkins.list.filter((item) => item.checkinDate >= start && item.checkinDate <= end).length;

      const target = currentTask && currentTask.targetValue ? currentTask.targetValue : 0;
      const progress = target > 0 ? Math.min(100, Math.round((weekCount / target) * 100)) : 0;

      this.setData({ currentTask, weekCount, progress, loading: false });
    } catch (err) {
      console.warn('加载运动任务失败', err);
      this.setData({ loading: false });
    }
  },

  /** ===== 表单交互 ===== */

  openSport() {
    this.setData({ showSport: true });
  },

  closeSport() {
    this.setData({ showSport: false });
  },

  onSportConfirm(event: DetailEvent<{ index: number; value: string }>) {
    this.setData({ sportIndex: event.detail.index, showSport: false });
  },

  openDate() {
    this.setData({ showDate: true });
  },

  closeDate() {
    this.setData({ showDate: false });
  },

  onDateConfirm(event: DetailEvent<number>) {
    const date = new Date(event.detail);
    this.setData({
      checkinDate: formatDate(date),
      dateText: formatDate(date),
      dateValue: event.detail,
      showDate: false,
    });
  },

  /** 开始时间 */
  openStart() {
    this.setData({ showStart: true });
  },

  closeStart() {
    this.setData({ showStart: false });
  },

  onStartConfirm(event: DetailEvent<{ index: number }>) {
    const startHour = event.detail.index;
    // 结束时间必须晚于开始时间
    const endHour = this.data.endHour > startHour ? this.data.endHour : startHour + 1;
    this.setData({
      startHour,
      endHour,
      endColumns: buildEndHours(startHour),
      showStart: false,
    });
  },

  /** 结束时间 */
  openEnd() {
    this.setData({ showEnd: true });
  },

  closeEnd() {
    this.setData({ showEnd: false });
  },

  onEndConfirm(event: DetailEvent<{ index: number }>) {
    const endHour = this.data.startHour + 1 + event.detail.index;
    this.setData({ endHour, showEnd: false });
  },

  onCaloriesChange(event: DetailEvent<number>) {
    this.setData({ calories: Number(event.detail) });
  },

  onDistanceChange(event: DetailEvent<string>) {
    this.setData({ distance: event.detail ?? '' });
  },

  /** 图片上传状态变化（由 image-uploader 组件回调） */
  onImagesChange(event: DetailEvent<{ urls: string[]; uploading: boolean }>) {
    this.setData({
      imageUrls: event.detail.urls,
      uploading: event.detail.uploading,
    });
  },

  /** 提交打卡 */
  async onSubmit() {
    const {
      imageUrls,
      uploading,
      calories,
      distance,
      submitting,
      checkinDate,
      startHour,
      endHour,
      sportIndex,
      sportColumns,
      noSportTypes,
    } = this.data;
    if (submitting) return;
    if (noSportTypes) {
      wx.showToast({ title: '暂未配置运动项目，请联系管理员', icon: 'none' });
      return;
    }
    if (uploading) {
      wx.showToast({ title: '图片上传中，请稍候', icon: 'none' });
      return;
    }
    if (imageUrls.length === 0) {
      wx.showToast({ title: '请上传打卡图片', icon: 'none' });
      return;
    }
    const distanceValue = Number(distance);
    if ((!calories || calories <= 0) && (!distance || Number.isNaN(distanceValue) || distanceValue <= 0)) {
      wx.showToast({ title: '请填写卡路里或运动里程', icon: 'none' });
      return;
    }

    this.setData({ submitting: true });
    try {
      await submitExerciseCheckin({
        exerciseTaskId: this.data.currentTask ? this.data.currentTask.id : undefined,
        sportType: sportColumns[sportIndex],
        checkinDate,
        startHour,
        endHour,
        calories: calories > 0 ? calories : undefined,
        distanceKm: distance && !Number.isNaN(distanceValue) ? distanceValue : undefined,
        imageUrls,
      });
      success('打卡已提交，等待审核');
      this.setData({ imageUrls: [], calories: 0, distance: '' });
      await this.loadTask();
    } catch (err) {
      console.warn('提交打卡失败', err);
    } finally {
      this.setData({ submitting: false });
    }
  },

  onRecords() {
    wx.navigateTo({ url: '/pages/checkin/exercise-records/index' });
  },

  /** ===== 请假 ===== */

  openLeave() {
    const today = new Date();
    const end = new Date(today);
    end.setDate(today.getDate() + 6);
    this.setData({
      showLeave: true,
      leaveStart: formatDate(today),
      leaveStartText: formatMonthDay(today),
      leaveEnd: formatDate(end),
      leaveEndText: formatMonthDay(end),
    });
  },

  closeLeave() {
    this.setData({ showLeave: false });
  },

  openLeaveDate() {
    this.setData({ showLeaveDate: true });
  },

  closeLeaveDate() {
    this.setData({ showLeaveDate: false });
  },

  onLeaveDateConfirm(event: DetailEvent<number>) {
    const start = new Date(event.detail);
    const end = new Date(start);
    end.setDate(start.getDate() + 6);
    this.setData({
      leaveStart: formatDate(start),
      leaveStartText: formatMonthDay(start),
      leaveEnd: formatDate(end),
      leaveEndText: formatMonthDay(end),
      leaveDateValue: event.detail,
      showLeaveDate: false,
    });
  },

  async onSubmitLeave() {
    if (this.data.leaveSubmitting) return;
    this.setData({ leaveSubmitting: true });
    try {
      await submitLeave(this.data.leaveStart, this.data.leaveEnd);
      success('请假已提交，等待审核');
      this.setData({ showLeave: false });
    } catch (err) {
      console.warn('提交请假失败', err);
      toastError('提交请假失败');
    } finally {
      this.setData({ leaveSubmitting: false });
    }
  },
});
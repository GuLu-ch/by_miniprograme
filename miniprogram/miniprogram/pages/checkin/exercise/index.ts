import { restartAnim } from '../../../utils/animate';
/**
 * pages/checkin/exercise/index.ts —— 运动打卡
 * 支持项目 / 日期 / 时间段（开始-结束小时）/ 卡路里或里程 / 图片；女性员工可申请每月一周请假。
 */

import {
  getExerciseTasks,
  getMyLeaves,
  getSportTypes,
  submitExerciseCheckin,
  submitLeave,
  type ExerciseTask,
  type LeaveRecord,
} from '../../../api/checkin';
import { getUser } from '../../../utils/auth';
import { error as toastError, info, success } from '../../../utils/toast';
import { formatDate, formatMonthDay, formatYearMonth, getMonday, parseDate } from '../../../utils/date';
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
    tasks: [] as ExerciseTask[],
    currentTask: null as ExerciseTask | null,
    taskColumns: ['自由打卡'],
    taskIndex: 0,
    showTask: false,
    weekCount: 0,
    pendingCount: 0,
    rejectedCount: 0,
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
    currentLeave: null as LeaveRecord | null,
    leaveButtonText: '本月请假',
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

  /** 加载本周任务、任务级进度与本人请假状态 */
  async loadTask() {
    this.setData({ loading: true });
    try {
      const weekStart = formatDate(getMonday(new Date()));
      const tasks = await getExerciseTasks(weekStart);

      // 保留用户当前选择；首次进入默认选中第一个任务，避免错误挂到自由打卡
      let taskIndex = this.data.taskIndex;
      if (taskIndex > tasks.length) taskIndex = tasks.length > 0 ? 1 : 0;
      if (this.data.tasks.length === 0 && tasks.length > 0) taskIndex = 1;
      const currentTask = taskIndex > 0 ? tasks[taskIndex - 1] ?? null : null;
      const target = currentTask?.targetValue ?? 0;
      const weekCount = currentTask?.approvedCount ?? 0;
      const pendingCount = currentTask?.pendingCount ?? 0;
      const rejectedCount = currentTask?.rejectedCount ?? 0;
      const progress = target > 0 ? Math.min(100, Math.round((weekCount / target) * 100)) : 0;

      let currentLeave: LeaveRecord | null = null;
      let leaveButtonText = '本月请假';
      if (this.data.isFemale) {
        try {
          const leaves = await getMyLeaves();
          // 请假月份按所在周的周一口径计算，与后端保持一致
          const monthKey = formatYearMonth(getMonday(new Date()));
          currentLeave = leaves.find((item) => item.month === monthKey) ?? null;
          if (currentLeave) {
            const statusText =
              currentLeave.status === 'approved'
                ? '已通过'
                : currentLeave.status === 'rejected'
                  ? '已驳回'
                  : '待审核';
            leaveButtonText = `本月请假 · ${statusText}`;
          }
        } catch (err) {
          console.warn('加载请假状态失败', err);
        }
      }

      this.setData({
        tasks,
        taskColumns: ['自由打卡', ...tasks.map((item) => item.title)],
        taskIndex,
        currentTask,
        weekCount,
        pendingCount,
        rejectedCount,
        progress,
        currentLeave,
        leaveButtonText,
        loading: false,
      });
      this.applyDateRange(currentTask);
    } catch (err) {
      console.warn('加载运动任务失败', err);
      this.setData({ loading: false });
    }
  },

  /** 按所选任务限制可选打卡日期，自由打卡仍限制在本月且不晚于今天 */
  applyDateRange(task: ExerciseTask | null) {
    const today = new Date();
    const monthStart = new Date(today.getFullYear(), today.getMonth(), 1);
    const start = task ? parseDate(task.startDate) : monthStart;
    const end = task && parseDate(task.endDate) < today ? parseDate(task.endDate) : today;
    const current = parseDate(this.data.checkinDate);
    const safeDate = current < start ? start : current > end ? end : current;
    this.setData({
      minDate: start.getTime(),
      maxDate: end.getTime(),
      checkinDate: formatDate(safeDate),
      dateText: formatDate(safeDate),
      dateValue: safeDate.getTime(),
    });
  },

  /** ===== 表单交互 ===== */

  openTask() {
    this.setData({ showTask: true });
  },

  closeTask() {
    this.setData({ showTask: false });
  },

  onTaskConfirm(event: DetailEvent<{ index: number; value: string }>) {
    const taskIndex = Number(event.detail.index);
    const currentTask = taskIndex > 0 ? this.data.tasks[taskIndex - 1] ?? null : null;
    this.setData({ taskIndex, currentTask, showTask: false });
    this.applyDateRange(currentTask);
  },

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
    if (this.data.currentLeave) {
      const leave = this.data.currentLeave;
      const statusText =
        leave.status === 'approved' ? '已通过' : leave.status === 'rejected' ? '已驳回' : '待审核';
      const reason = leave.rejectReason ? `，驳回原因：${leave.rejectReason}` : '';
      info(`本月已提交请假（${statusText}）${reason}`);
      return;
    }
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
      await this.loadTask();
    } catch (err) {
      // 请求层已展示后端具体原因，这里仅在缺少提示时兜底
      console.warn('提交请假失败', err);
      if (!(err instanceof Error && err.message)) toastError('提交请假失败');
    } finally {
      this.setData({ leaveSubmitting: false });
    }
  },
});
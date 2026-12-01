/**
 * api/checkin.ts —— 打卡接口
 * 对应 doc/API接口文档.md 第 6 节。
 */

import { get, post } from '../utils/request';

/** 运动项目（后台维护） */
export interface SportType {
  id: number;
  name: string;
  sortOrder: number;
}

/** 运动项目列表 */
export const getSportTypes = (): Promise<SportType[]> => get<SportType[]>('/sport-types');

/** 运动任务 */
export interface ExerciseTask {
  id: number;
  title: string;
  startDate: string;
  endDate: string;
  targetValue: number | null;
  departmentIds: number[];
  /** 当前用户已提交次数（含待审核、已通过、已驳回） */
  submittedCount: number;
  /** 当前用户待审核次数 */
  pendingCount: number;
  /** 当前用户审核通过次数 */
  approvedCount: number;
  /** 当前用户被驳回次数 */
  rejectedCount: number;
}

/** 运动打卡记录 */
export interface ExerciseCheckin {
  id: number;
  sportType: string;
  checkinDate: string;
  startHour: number;
  endHour: number;
  calories: number | null;
  distanceKm: number | null;
  imageUrls: string[];
  status: string;
  rejectReason: string | null;
  taskTitle: string | null;
  createdAt: string;
}

/** 运动打卡参数 */
export interface ExerciseCheckinParams {
  exerciseTaskId?: number;
  sportType: string;
  checkinDate: string;
  startHour: number;
  endHour: number;
  calories?: number;
  distanceKm?: number;
  imageUrls: string[];
}

/** 请假记录 */
export interface LeaveRecord {
  id: number;
  month: string;
  startDate: string;
  endDate: string;
  status: string;
  rejectReason: string | null;
  createdAt: string;
}

/** 季度任务 */
export interface QuarterlyTask {
  id: number;
  title: string;
  taskType: string;
  month: string;
  description: string | null;
  targetValue: number | null;
  startDate: string;
  endDate: string;
  departmentIds: number[];
}

/** 任务打卡记录 */
export interface TaskCheckinRecord {
  id: number;
  taskId: number;
  taskTitle: string;
  taskType: string;
  imageUrls: string[];
  remark: string | null;
  status: string;
  rejectReason: string | null;
  createdAt: string;
}

/** 证书 */
export interface CertificateRecord {
  id: number;
  certificateName: string;
  imageUrls: string[];
  issuedDate: string | null;
  issuer: string | null;
  status: string;
  rejectReason: string | null;
  createdAt: string;
}

/** 证书提交参数 */
export interface CertificateParams {
  certificateName: string;
  imageUrls: string[];
  issuedDate?: string;
  issuer?: string;
}

/** 运动任务列表（员工只看到本部门的，可传某周任意一天筛选） */
export const getExerciseTasks = (startDate?: string): Promise<ExerciseTask[]> =>
  get<ExerciseTask[]>('/exercise-tasks', { query: { startDate } });

/** 提交运动打卡 */
export const submitExerciseCheckin = (params: ExerciseCheckinParams): Promise<{ id: number }> =>
  post<{ id: number }>('/exercise-checkins', params);

/** 我的运动打卡记录 */
export const getMyExerciseCheckins = (
  page = 1,
  pageSize = 20
): Promise<{ total: number; list: ExerciseCheckin[] }> =>
  get<{ total: number; list: ExerciseCheckin[] }>('/exercise-checkins/mine', { query: { page, pageSize } });

/** 提交请假 */
export const submitLeave = (startDate: string, endDate: string): Promise<void> =>
  post<void>('/leave', { startDate, endDate });

/** 我的请假记录 */
export const getMyLeaves = (): Promise<LeaveRecord[]> => get<LeaveRecord[]>('/leave/mine');

/** 季度任务列表 */
export const getQuarterlyTasks = (month?: string): Promise<QuarterlyTask[]> =>
  get<QuarterlyTask[]>('/quarterly-tasks', { query: { month } });

/** 提交任务打卡 */
export const submitTaskCheckin = (taskId: number, imageUrls: string[], remark?: string): Promise<void> =>
  post<void>('/task-checkins', { quarterlyTaskId: taskId, imageUrls, remark });

/** 我的任务打卡记录 */
export const getMyTaskCheckins = (): Promise<TaskCheckinRecord[]> => get<TaskCheckinRecord[]>('/task-checkins/mine');

/** 提交证书 */
export const submitCertificate = (params: CertificateParams): Promise<void> => post<void>('/certificates', params);

/** 我的证书 */
export const getMyCertificates = (): Promise<CertificateRecord[]> => get<CertificateRecord[]>('/certificates/mine');

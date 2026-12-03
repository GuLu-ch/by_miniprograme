import { del, get, post, put } from '../request';

/** 审核状态 */
export type ReviewStatus = 'pending' | 'approved' | 'rejected';

/** 季度任务类型 */
export type QuarterlyTaskType = 'location' | 'sport' | 'art';

/** 分页响应 */
export interface CheckinPage<T> {
  total: number;
  list: T[];
}

/** 运动项目 */
export interface SportType {
  id: number;
  name: string;
  sortOrder: number;
}

export interface SportTypePayload {
  name: string;
  sortOrder: number;
}

/** 运动任务 */
export interface ExerciseTask {
  id: number;
  title: string;
  startDate: string;
  endDate: string;
  targetValue: number | null;
  departmentIds: number[];
  submittedCount: number;
  pendingCount: number;
  approvedCount: number;
  rejectedCount: number;
}

export interface ExerciseTaskPayload {
  title: string;
  startDate: string;
  endDate: string;
  targetValue?: number | null;
  departmentIds: number[];
}

/** 运动打卡 */
export interface ExerciseCheckin {
  id: number;
  sportType: string;
  checkinDate: string;
  startHour: number;
  endHour: number;
  calories: number | null;
  distanceKm: number | null;
  imageUrls: string[];
  status: ReviewStatus;
  rejectReason: string | null;
  taskTitle: string | null;
  userName: string | null;
  createdAt: string;
}

/** 季度任务 */
export interface QuarterlyTask {
  id: number;
  title: string;
  taskType: QuarterlyTaskType;
  month: string;
  description: string | null;
  targetValue: number | null;
  startDate: string;
  endDate: string;
  departmentIds: number[];
}

export interface QuarterlyTaskPayload {
  title: string;
  taskType: QuarterlyTaskType;
  month: string;
  description?: string | null;
  targetValue?: number | null;
  startDate: string;
  endDate: string;
  departmentIds: number[];
}

/** 季度任务打卡 */
export interface TaskCheckin {
  id: number;
  taskId: number;
  taskTitle: string;
  taskType: QuarterlyTaskType;
  imageUrls: string[];
  remark: string | null;
  status: ReviewStatus;
  rejectReason: string | null;
  userName: string | null;
  createdAt: string;
}

/** 从业证书 */
export interface CertificateRecord {
  id: number;
  certificateName: string;
  imageUrls: string[];
  issuedDate: string | null;
  issuer: string | null;
  status: ReviewStatus;
  rejectReason: string | null;
  userName: string | null;
  createdAt: string;
}

/** 请假记录 */
export interface LeaveRecord {
  id: number;
  month: string;
  startDate: string;
  endDate: string;
  status: ReviewStatus;
  rejectReason: string | null;
  userName: string | null;
  createdAt: string;
}

/** 审核查询参数 */
export interface ReviewQuery {
  status?: ReviewStatus;
  page: number;
  pageSize: number;
}

/** 审核入参 */
export interface ReviewPayload {
  status: 'approved' | 'rejected';
  rejectReason?: string;
}

// ===== 运动项目 =====

export const fetchSportTypes = (): Promise<SportType[]> => get<SportType[]>('/sport-types');

export const createSportType = (payload: SportTypePayload): Promise<void> =>
  post<void>('/sport-types', payload);

export const updateSportType = (id: number, payload: SportTypePayload): Promise<void> =>
  put<void>(`/sport-types/${id}`, payload);

export const deleteSportType = (id: number): Promise<void> =>
  del<void>(`/sport-types/${id}`);

// ===== 运动任务 =====

export const fetchExerciseTasks = (startDate?: string): Promise<ExerciseTask[]> =>
  get<ExerciseTask[]>('/exercise-tasks', { params: { startDate } });

export const createExerciseTask = (payload: ExerciseTaskPayload): Promise<void> =>
  post<void>('/exercise-tasks', payload);

export const updateExerciseTask = (id: number, payload: ExerciseTaskPayload): Promise<void> =>
  put<void>(`/exercise-tasks/${id}`, payload);

export const deleteExerciseTask = (id: number): Promise<void> =>
  del<void>(`/exercise-tasks/${id}`);

// ===== 运动打卡审核 =====

export const fetchExerciseCheckins = (query: ReviewQuery): Promise<CheckinPage<ExerciseCheckin>> =>
  get<CheckinPage<ExerciseCheckin>>('/exercise-checkins', {
    params: {
      status: query.status || undefined,
      page: query.page,
      pageSize: query.pageSize
    }
  });

export const reviewExerciseCheckin = (id: number, payload: ReviewPayload): Promise<void> =>
  put<void>(`/exercise-checkins/${id}/review`, payload);

// ===== 季度任务 =====

export const fetchQuarterlyTasks = (month?: string): Promise<QuarterlyTask[]> =>
  get<QuarterlyTask[]>('/quarterly-tasks', { params: { month } });

export const createQuarterlyTask = (payload: QuarterlyTaskPayload): Promise<void> =>
  post<void>('/quarterly-tasks', payload);

export const updateQuarterlyTask = (id: number, payload: QuarterlyTaskPayload): Promise<void> =>
  put<void>(`/quarterly-tasks/${id}`, payload);

export const deleteQuarterlyTask = (id: number): Promise<void> =>
  del<void>(`/quarterly-tasks/${id}`);

// ===== 季度任务打卡审核 =====

export const fetchTaskCheckins = (query: ReviewQuery): Promise<CheckinPage<TaskCheckin>> =>
  get<CheckinPage<TaskCheckin>>('/task-checkins', {
    params: {
      status: query.status || undefined,
      page: query.page,
      pageSize: query.pageSize
    }
  });

export const reviewTaskCheckin = (id: number, payload: ReviewPayload): Promise<void> =>
  put<void>(`/task-checkins/${id}/review`, payload);

// ===== 证书审核 =====

export const fetchCertificates = (query: ReviewQuery): Promise<CheckinPage<CertificateRecord>> =>
  get<CheckinPage<CertificateRecord>>('/certificates', {
    params: {
      status: query.status || undefined,
      page: query.page,
      pageSize: query.pageSize
    }
  });

export const reviewCertificate = (id: number, payload: ReviewPayload): Promise<void> =>
  put<void>(`/certificates/${id}/review`, payload);

// ===== 请假审核 =====

export const fetchLeaves = (query: ReviewQuery): Promise<CheckinPage<LeaveRecord>> =>
  get<CheckinPage<LeaveRecord>>('/leave', {
    params: {
      status: query.status || undefined,
      page: query.page,
      pageSize: query.pageSize
    }
  });

export const reviewLeave = (id: number, payload: ReviewPayload): Promise<void> =>
  put<void>(`/leave/${id}/review`, payload);

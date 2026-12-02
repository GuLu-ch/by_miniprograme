import type { AuthUser, Department, Gender, UserRole } from '@/types/auth';
import { del, get, post, put } from '../request';

/** 后台用户列表项 */
export interface AdminUser extends AuthUser {
  isActive: boolean;
  openidBound: boolean;
  createdAt: string;
  updatedAt: string;
}

/** 用户列表响应 */
export interface AdminUserList {
  total: number;
  list: AdminUser[];
}

/** 用户列表查询参数 */
export interface EmployeeQuery {
  keyword?: string;
  departmentId?: number;
  role?: UserRole;
  gender?: Gender;
  isActive?: boolean;
  page: number;
  pageSize: number;
}

/** 新增用户参数 */
export interface CreateEmployeePayload {
  name: string;
  phone: string;
  role: UserRole;
  gender?: Gender | null;
  avatarUrl?: string;
  password?: string;
  departmentIds: number[];
}

/** 编辑用户参数 */
export interface UpdateEmployeePayload {
  name: string;
  phone: string;
  role: UserRole;
  gender?: Gender | null;
  avatarUrl?: string;
  departmentIds: number[];
}

/** 获取用户列表（管理员） */
export const fetchEmployees = (query: EmployeeQuery): Promise<AdminUserList> =>
  get<AdminUserList>('/users', {
    params: {
      keyword: query.keyword || undefined,
      departmentId: query.departmentId || undefined,
      role: query.role || undefined,
      gender: query.gender || undefined,
      isActive: query.isActive === undefined ? undefined : query.isActive,
      page: query.page,
      pageSize: query.pageSize
    }
  });

/** 新增员工 */
export const createEmployee = (payload: CreateEmployeePayload): Promise<{ id: number }> =>
  post<{ id: number }>('/users', payload);

/** 修改员工与部门 */
export const updateEmployee = (id: number, payload: UpdateEmployeePayload): Promise<void> =>
  put<void>(`/users/${id}`, payload);

/** 重置后台账号密码 */
export const resetEmployeePassword = (id: number, password: string): Promise<void> =>
  put<void>(`/users/${id}/password`, { password });

/** 启用或停用账号 */
export const setEmployeeStatus = (id: number, isActive: boolean): Promise<void> =>
  put<void>(`/users/${id}/status`, { isActive });

/** 解绑微信 */
export const unbindEmployeeOpenid = (id: number): Promise<void> =>
  del<void>(`/users/${id}/openid`);

/** 部门列表 */
export const fetchDepartments = (): Promise<Department[]> =>
  get<Department[]>('/departments');

/** 新增部门 */
export const createDepartment = (name: string): Promise<{ id: number }> =>
  post<{ id: number }>('/departments', { name });

/** 修改部门 */
export const updateDepartment = (id: number, name: string): Promise<void> =>
  put<void>(`/departments/${id}`, { name });

/** 删除部门 */
export const deleteDepartment = (id: number): Promise<void> =>
  del<void>(`/departments/${id}`);

/** 后台角色 */
export type UserRole = 'admin' | 'chef' | 'staff';

/** 性别 */
export type Gender = 'male' | 'female';

/** 部门 */
export interface Department {
  id: number;
  name: string;
}

/** 登录用户 */
export interface AuthUser {
  id: number;
  name: string;
  phone: string;
  role: UserRole;
  gender: Gender | null;
  avatarUrl: string;
  departments: Department[];
}

/** 登录响应 */
export interface LoginResult {
  token: string;
  user: AuthUser;
  isFirstLogin: boolean;
}

export type Role =
  | 'student'
  | 'company_rep'
  | 'company_supervisor'
  | 'coordinator'
  | 'faculty_approver'
  | 'advisor'
  | 'finance_officer'
  | 'financial_approver'
  | 'admin';

export interface User {
  id: string;
  email: string;
  fullName: string;
  role: Role;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

export interface ApiError {
  status: number;
  message: string;
  fieldErrors?: Record<string, string[]>;
}

export interface AuthSession {
  user: User;
  accessToken: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface LoginResponse {
  user: User;
  accessToken: string;
}

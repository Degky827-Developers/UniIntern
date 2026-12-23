export type Role =
  | 'student'
  | 'company_rep'
  | 'company_supervisor'
  | 'coordinator'
  | 'faculty_approver'
  | 'academic_advisor'
  | 'evaluator'
  | 'finance_officer'
  | 'financial_approver'
  | 'system_admin';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}

export interface ApiError {
  code: number;
  message: string;
  field_errors?: Record<string, string[]>;
}

export interface AuthSession {
  user: User;
  access_token: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface LoginResponse {
  user: User;
  access_token: string;
}

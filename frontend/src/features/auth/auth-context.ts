import { createContext } from 'react';
import type { AuthSession, LoginCredentials, Role, User } from '@/types';

export interface AuthContextValue {
  user: User | null;
  role: Role | null;
  access_token: string | null;
  isAuthenticated: boolean;
  login: (credentials: LoginCredentials) => Promise<AuthSession>;
  logout: () => void;
  setSession: (session: AuthSession) => void;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);

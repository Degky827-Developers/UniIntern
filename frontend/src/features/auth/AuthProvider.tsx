import { useCallback, useMemo, useState, type ReactNode } from 'react';
import { AuthContext } from '@/features/auth/auth-context';
import { apiClient } from '@/lib/api/client';
import { sessionStore } from '@/lib/storage';
import type { AuthSession, LoginCredentials, LoginResponse } from '@/types';

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [session, setSessionState] = useState<AuthSession | null>(() => sessionStore.get());

  const setSession = useCallback((nextSession: AuthSession) => {
    sessionStore.set(nextSession);
    setSessionState(nextSession);
  }, []);

  const logout = useCallback(() => {
    sessionStore.clear();
    setSessionState(null);
  }, []);

  const login = useCallback(
    async (credentials: LoginCredentials): Promise<AuthSession> => {
      const { data } = await apiClient.post<LoginResponse>('/auth/login', credentials);
      const nextSession: AuthSession = {
        user: data.user,
        access_token: data.access_token,
      };
      setSession(nextSession);
      return nextSession;
    },
    [setSession],
  );

  const value = useMemo(
    () => ({
      user: session?.user ?? null,
      role: session?.user.role ?? null,
      access_token: session?.access_token ?? null,
      isAuthenticated: Boolean(session?.access_token && session?.user),
      login,
      logout,
      setSession,
    }),
    [session, login, logout, setSession],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

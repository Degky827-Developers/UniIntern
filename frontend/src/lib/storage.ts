import type { AuthSession } from '@/types';

const SESSION_KEY = 'uniintern_session';

/**
 * Small storage abstraction over sessionStorage so persistence can be swapped
 * (e.g. to memory or cookie-backed auth) without touching callers.
 */
export const sessionStore = {
  get(): AuthSession | null {
    try {
      const raw = window.sessionStorage.getItem(SESSION_KEY);
      if (!raw) return null;
      return JSON.parse(raw) as AuthSession;
    } catch {
      return null;
    }
  },

  set(session: AuthSession): void {
    try {
      window.sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
    } catch {
      // Ignore storage quota or private-browsing errors
    }
  },

  clear(): void {
    try {
      window.sessionStorage.removeItem(SESSION_KEY);
    } catch {
      // Ignore storage errors
    }
  },

  getAccessToken(): string | null {
    return this.get()?.access_token ?? null;
  },
};

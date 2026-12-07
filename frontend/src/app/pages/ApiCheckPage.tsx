import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { apiClient } from '@/lib/api/client';
import type { ApiError, User } from '@/types';

export function ApiCheckPage() {
  const { user, role, isAuthenticated, login, logout } = useAuth();
  const [meResult, setMeResult] = useState<User | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleMockLogin() {
    setError(null);
    setLoading(true);
    try {
      await login({ email: 'student@uniintern.edu', password: 'demo-password' });
    } catch (err) {
      const apiError = err as ApiError;
      setError(`${apiError.status}: ${apiError.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function handleFetchMe() {
    setError(null);
    setLoading(true);
    try {
      const { data } = await apiClient.get<User>('/auth/me');
      setMeResult(data);
    } catch (err) {
      const apiError = err as ApiError;
      setError(`${apiError.status}: ${apiError.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function handleForce401() {
    setError(null);
    try {
      await apiClient.get('/auth/force-401');
    } catch (err) {
      const apiError = err as ApiError;
      setError(`${apiError.status}: ${apiError.message}`);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">API Check</h1>
        <p className="mt-1 text-sm text-slate-600">
          Temporary page to verify Axios, AuthContext, and MSW mock handlers.
        </p>
      </div>

      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          onClick={handleMockLogin}
          disabled={loading}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          Run Mock Login
        </button>
        <button
          type="button"
          onClick={handleFetchMe}
          disabled={loading}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          Call GET /auth/me
        </button>
        <button
          type="button"
          onClick={handleForce401}
          className="rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50"
        >
          Force 401 (Redirect to /login)
        </button>
        {isAuthenticated && (
          <button
            type="button"
            onClick={() => {
              logout();
              setMeResult(null);
            }}
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Logout
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="text-sm font-semibold text-slate-900">AuthContext State</h2>
          <dl className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between gap-2">
              <dt className="text-slate-500">Authenticated</dt>
              <dd className="font-medium text-slate-900">{isAuthenticated ? 'Yes' : 'No'}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-500">User</dt>
              <dd className="font-medium text-slate-900">{user ? user.fullName : 'None'}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-500">Email</dt>
              <dd className="font-medium text-slate-900">{user ? user.email : 'None'}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-slate-500">Role</dt>
              <dd className="font-medium text-slate-900">{role ?? 'None'}</dd>
            </div>
          </dl>
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="text-sm font-semibold text-slate-900">GET /auth/me Response</h2>
          {meResult ? (
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">ID</dt>
                <dd className="font-medium text-slate-900">{meResult.id}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">Name</dt>
                <dd className="font-medium text-slate-900">{meResult.fullName}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-500">Role</dt>
                <dd className="font-medium text-slate-900">{meResult.role}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-3 text-sm text-slate-500">Not fetched yet.</p>
          )}
        </section>
      </div>

      <div className="text-sm">
        <Link to="/dashboard" className="font-medium text-blue-600 hover:underline">
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}

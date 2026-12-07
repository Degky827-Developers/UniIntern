import { GraduationCap } from 'lucide-react';
import { Link, Outlet } from 'react-router-dom';

export function AuthLayout() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-100 px-4 py-8">
      <div className="mb-6 flex items-center gap-2 text-slate-900">
        <GraduationCap className="h-7 w-7 text-blue-600" aria-hidden="true" />
        <Link to="/" className="text-xl font-semibold tracking-tight">
          UniIntern
        </Link>
      </div>

      <main className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <Outlet />
      </main>
    </div>
  );
}

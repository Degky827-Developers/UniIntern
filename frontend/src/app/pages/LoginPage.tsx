import { Link } from 'react-router-dom';

export function LoginPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Sign in</h1>
        <p className="mt-1 text-sm text-slate-600">Sign in to your UniIntern account.</p>
      </div>

      <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
        Authentication will be connected in a later step.
      </p>

      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-sm">
        <Link to="/register" className="font-medium text-blue-600 hover:underline">
          Create an account
        </Link>
        <Link to="/dashboard" className="font-medium text-slate-700 hover:underline">
          Go to Dashboard
        </Link>
      </div>
    </div>
  );
}

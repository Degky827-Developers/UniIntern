import { Link } from 'react-router-dom';

export function RegisterPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Create account</h1>
        <p className="mt-1 text-sm text-slate-600">Register for UniIntern.</p>
      </div>

      <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
        Registration will be connected in a later step.
      </p>

      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 text-sm">
        <Link to="/login" className="font-medium text-blue-600 hover:underline">
          Back to Sign in
        </Link>
        <Link to="/dashboard" className="font-medium text-slate-700 hover:underline">
          Go to Dashboard
        </Link>
      </div>
    </div>
  );
}

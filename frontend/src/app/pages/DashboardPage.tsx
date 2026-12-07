import { Link } from 'react-router-dom';

export function DashboardPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Dashboard</h1>
        <p className="mt-1 text-sm text-slate-600">
          Welcome to UniIntern. Role-specific modules will appear here.
        </p>
      </div>

      <div className="flex flex-wrap gap-3 text-sm">
        <Link to="/login" className="font-medium text-blue-600 hover:underline">
          Login
        </Link>
        <Link to="/register" className="font-medium text-blue-600 hover:underline">
          Register
        </Link>
        <Link to="/api-check" className="font-medium text-blue-600 hover:underline">
          API Check
        </Link>
        <Link to="/ui-demo" className="font-medium text-blue-600 hover:underline">
          UI Demo
        </Link>
        <Link to="/403" className="font-medium text-blue-600 hover:underline">
          403 Page
        </Link>
        <Link to="/404" className="font-medium text-blue-600 hover:underline">
          404 Page
        </Link>
      </div>
    </div>
  );
}

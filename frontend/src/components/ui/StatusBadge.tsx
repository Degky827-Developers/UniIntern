import { cn } from '@/lib/utils';

export type ApplicationStatus = 'pending' | 'accepted' | 'rejected' | 'returned';

export type AttendanceStatus =
  'present' | 'absent' | 'late' | 'excused' | 'pending_verification' | 'approved';

export type PaymentStatus =
  | 'not_eligible'
  | 'eligibility_pending'
  | 'verified'
  | 'approved'
  | 'awaiting_budget'
  | 'processing'
  | 'paid'
  | 'failed'
  | 'reconciliation_required';

export type StatusType = ApplicationStatus | AttendanceStatus | PaymentStatus;

interface StatusMeta {
  label: string;
  className: string;
}

const STATUS_MAP: Record<StatusType, StatusMeta> = {
  // Application
  pending: {
    label: 'Pending',
    className: 'bg-amber-50 text-amber-800 border-amber-200',
  },
  accepted: {
    label: 'Accepted',
    className: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  },
  rejected: {
    label: 'Rejected',
    className: 'bg-red-50 text-red-800 border-red-200',
  },
  returned: {
    label: 'Returned',
    className: 'bg-orange-50 text-orange-800 border-orange-200',
  },

  // Attendance
  present: {
    label: 'Present',
    className: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  },
  absent: {
    label: 'Absent',
    className: 'bg-red-50 text-red-800 border-red-200',
  },
  late: {
    label: 'Late',
    className: 'bg-amber-50 text-amber-800 border-amber-200',
  },
  excused: {
    label: 'Excused',
    className: 'bg-slate-100 text-slate-700 border-slate-200',
  },
  pending_verification: {
    label: 'Pending Verification',
    className: 'bg-amber-50 text-amber-800 border-amber-200',
  },
  approved: {
    label: 'Approved',
    className: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  },

  // Payment
  not_eligible: {
    label: 'Not Eligible',
    className: 'bg-slate-100 text-slate-700 border-slate-200',
  },
  eligibility_pending: {
    label: 'Eligibility Pending',
    className: 'bg-amber-50 text-amber-800 border-amber-200',
  },
  verified: {
    label: 'Verified',
    className: 'bg-primary-50 text-primary-800 border-primary-200',
  },
  awaiting_budget: {
    label: 'Awaiting Budget',
    className: 'bg-orange-50 text-orange-800 border-orange-200',
  },
  processing: {
    label: 'Processing',
    className: 'bg-primary-50 text-primary-800 border-primary-200',
  },
  paid: {
    label: 'Paid',
    className: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  },
  failed: {
    label: 'Failed',
    className: 'bg-red-50 text-red-800 border-red-200',
  },
  reconciliation_required: {
    label: 'Reconciliation Required',
    className: 'bg-rose-50 text-rose-800 border-rose-200',
  },
};

export interface StatusBadgeProps {
  status: StatusType;
  className?: string;
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const meta = STATUS_MAP[status];

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap',
        meta.className,
        className,
      )}
    >
      {meta.label}
    </span>
  );
}

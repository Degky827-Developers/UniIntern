import { zodResolver } from '@hookform/resolvers/zod';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import {
  Button,
  Card,
  Checkbox,
  ConfirmDialog,
  DataTable,
  EmptyState,
  ErrorState,
  FormField,
  Input,
  Modal,
  PageHeader,
  Select,
  Spinner,
  StatusBadge,
  Textarea,
  useToast,
  type ApplicationStatus,
  type AttendanceStatus,
  type DataTableColumn,
  type PaymentStatus,
  type StatusType,
} from '@/components/ui';

const demoSchema = z.object({
  studentName: z.string().min(2, 'Enter at least 2 characters'),
  department: z.string().min(1, 'Select a department'),
  notes: z.string().optional(),
  agreeTerms: z.boolean().refine((val) => val, 'You must confirm the details'),
});

type DemoFormValues = z.infer<typeof demoSchema>;

interface DemoApplicationRow {
  id: string;
  student: string;
  company: string;
  status: StatusType;
}

const DEMO_ROWS: DemoApplicationRow[] = [
  { id: 'APP-101', student: 'Amina Hassan', company: 'Northstar Labs', status: 'pending' },
  { id: 'APP-102', student: 'Daniel Bekele', company: 'BluePeak Systems', status: 'accepted' },
  { id: 'APP-103', student: 'Sara Tesfaye', company: 'KitePay Finance', status: 'returned' },
];

const APPLICATION_STATUSES: ApplicationStatus[] = ['pending', 'accepted', 'rejected', 'returned'];
const ATTENDANCE_STATUSES: AttendanceStatus[] = [
  'present',
  'absent',
  'late',
  'excused',
  'pending_verification',
  'approved',
];
const PAYMENT_STATUSES: PaymentStatus[] = [
  'not_eligible',
  'eligibility_pending',
  'verified',
  'approved',
  'awaiting_budget',
  'processing',
  'paid',
  'failed',
  'reconciliation_required',
];

export function UiDemoPage() {
  const toast = useToast();
  const [modalOpen, setModalOpen] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [tableState, setTableState] = useState<'data' | 'loading' | 'empty' | 'error'>('data');

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<DemoFormValues>({
    resolver: zodResolver(demoSchema),
    defaultValues: {
      studentName: '',
      department: '',
      notes: '',
      agreeTerms: false,
    },
  });

  function onSubmit(values: DemoFormValues) {
    toast.success('Form submitted', `${values.studentName} (${values.department})`);
    reset();
  }

  const columns: Array<DataTableColumn<DemoApplicationRow>> = [
    { key: 'id', header: 'ID', accessor: 'id' },
    { key: 'student', header: 'Student', accessor: 'student' },
    { key: 'company', header: 'Company', accessor: 'company' },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="UI Kit Demo"
        description="Interactive preview of all shared UniIntern UI components."
        actions={
          <>
            <Button variant="secondary" size="sm" onClick={() => setModalOpen(true)}>
              Open Modal
            </Button>
            <Button size="sm" onClick={() => toast.info('Saved draft', 'Preview toast message.')}>
              Show Toast
            </Button>
          </>
        }
      />

      <Card className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Buttons & Spinner</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary">Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="danger">Danger</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="primary" size="sm">
            Small
          </Button>
          <Button variant="primary" loading>
            Saving
          </Button>
          <Spinner size="sm" />
          <Spinner size="md" />
          <Spinner size="lg" />
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Status Badges</h2>
        <div className="space-y-3">
          <div>
            <p className="mb-1.5 text-xs font-medium text-slate-500 uppercase">Application</p>
            <div className="flex flex-wrap gap-2">
              {APPLICATION_STATUSES.map((status) => (
                <StatusBadge key={status} status={status} />
              ))}
            </div>
          </div>
          <div>
            <p className="mb-1.5 text-xs font-medium text-slate-500 uppercase">Attendance</p>
            <div className="flex flex-wrap gap-2">
              {ATTENDANCE_STATUSES.map((status) => (
                <StatusBadge key={status} status={status} />
              ))}
            </div>
          </div>
          <div>
            <p className="mb-1.5 text-xs font-medium text-slate-500 uppercase">Payment</p>
            <div className="flex flex-wrap gap-2">
              {PAYMENT_STATUSES.map((status) => (
                <StatusBadge key={status} status={status} />
              ))}
            </div>
          </div>
        </div>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">
          Form Controls (React Hook Form + Zod)
        </h2>
        <form onSubmit={handleSubmit(onSubmit)} className="grid gap-4 sm:grid-cols-2" noValidate>
          <FormField
            label="Student Name"
            htmlFor="demo-student-name"
            required
            hint="Enter the student's full legal name."
            error={errors.studentName?.message}
          >
            <Input
              id="demo-student-name"
              placeholder="e.g. Amina Hassan"
              error={errors.studentName?.message}
              {...register('studentName')}
            />
          </FormField>

          <FormField
            label="Department"
            htmlFor="demo-department"
            required
            error={errors.department?.message}
          >
            <Select
              id="demo-department"
              placeholder="Choose a department"
              error={errors.department?.message}
              options={[
                { label: 'Computer Science', value: 'cs' },
                { label: 'Software Engineering', value: 'se' },
                { label: 'Electrical Engineering', value: 'ee' },
              ]}
              {...register('department')}
            />
          </FormField>

          <FormField
            label="Notes"
            htmlFor="demo-notes"
            hint="Optional placement notes."
            className="sm:col-span-2"
          >
            <Textarea
              id="demo-notes"
              placeholder="Add any relevant placement notes..."
              {...register('notes')}
            />
          </FormField>

          <div className="sm:col-span-2">
            <Checkbox
              label="I confirm these details are accurate"
              error={errors.agreeTerms?.message}
              {...register('agreeTerms')}
            />
            {errors.agreeTerms?.message && (
              <p role="alert" className="mt-1 text-xs font-medium text-red-600">
                {errors.agreeTerms.message}
              </p>
            )}
          </div>

          <div className="flex gap-2 sm:col-span-2">
            <Button type="submit" loading={isSubmitting}>
              Submit Form
            </Button>
            <Button type="button" variant="secondary" onClick={() => reset()}>
              Reset
            </Button>
          </div>
        </form>
      </Card>

      <Card className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Dialogs & Toasts</h2>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => setModalOpen(true)}>
            Modal
          </Button>
          <Button variant="secondary" onClick={() => setConfirmOpen(true)}>
            Confirm Dialog
          </Button>
          <Button variant="danger" onClick={() => setRejectOpen(true)}>
            Reject with Reason
          </Button>
          <Button variant="ghost" onClick={() => toast.success('Approved', 'Record updated.')}>
            Success Toast
          </Button>
          <Button variant="ghost" onClick={() => toast.error('Request failed', 'Please retry.')}>
            Error Toast
          </Button>
          <Button variant="ghost" onClick={() => toast.info('Heads up', 'Sync scheduled.')}>
            Info Toast
          </Button>
        </div>
      </Card>

      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-slate-900">DataTable States</h2>
          <div className="flex flex-wrap gap-2">
            {(['data', 'loading', 'empty', 'error'] as const).map((mode) => (
              <Button
                key={mode}
                size="sm"
                variant={tableState === mode ? 'primary' : 'secondary'}
                onClick={() => setTableState(mode)}
              >
                {mode}
              </Button>
            ))}
          </div>
        </div>

        <DataTable
          data={tableState === 'empty' ? [] : DEMO_ROWS}
          columns={columns}
          rowKey={(row) => row.id}
          loading={tableState === 'loading'}
          error={tableState === 'error' ? 'Failed to load internship applications.' : null}
          onRetry={() => setTableState('data')}
          emptyTitle="No applications yet"
          emptyDescription="Submitted internship applications will appear here."
          emptyAction={
            <Button size="sm" onClick={() => setTableState('data')}>
              Load Sample Rows
            </Button>
          }
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <EmptyState
          title="No log entries"
          description="Weekly attendance logs will appear once submitted."
        />
        <ErrorState
          title="Sync failed"
          message="Could not reach the server."
          onRetry={() => toast.info('Retrying', 'Attempting to reconnect...')}
        />
      </div>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Placement Summary"
        description="Press ESC or click outside to close."
        footer={
          <Button variant="secondary" onClick={() => setModalOpen(false)}>
            Close
          </Button>
        }
      >
        <p className="text-sm text-slate-600">
          This modal traps keyboard focus and restores focus to the trigger button on close.
        </p>
      </Modal>

      <ConfirmDialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={() => {
          setConfirmOpen(false);
          toast.success('Confirmed', 'Action completed.');
        }}
        title="Approve placement?"
        description="The student will be notified immediately."
        confirmLabel="Approve"
      />

      <ConfirmDialog
        open={rejectOpen}
        onClose={() => setRejectOpen(false)}
        onConfirm={(reason) => {
          setRejectOpen(false);
          toast.error('Application returned', reason);
        }}
        title="Return for correction"
        description="Explain what the student needs to update."
        confirmLabel="Return Application"
        variant="danger"
        requireReason
        reasonLabel="Correction reason"
      />
    </div>
  );
}

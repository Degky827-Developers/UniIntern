import { useId, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { FormField } from '@/components/ui/FormField';
import { Modal } from '@/components/ui/Modal';
import { Textarea } from '@/components/ui/Textarea';

export interface ConfirmDialogProps {
  open: boolean;
  onClose: () => void;
  onConfirm: (reason?: string) => void | Promise<void>;
  title: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: 'primary' | 'danger';
  loading?: boolean;
  requireReason?: boolean;
  reasonLabel?: string;
  reasonPlaceholder?: string;
}

export function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'primary',
  loading = false,
  requireReason = false,
  reasonLabel = 'Reason',
  reasonPlaceholder = 'Provide a reason for this action...',
}: ConfirmDialogProps) {
  const reasonId = useId();
  const [reason, setReason] = useState('');
  const [reasonError, setReasonError] = useState<string | undefined>();

  function handleClose() {
    setReason('');
    setReasonError(undefined);
    onClose();
  }

  async function handleConfirm() {
    if (requireReason) {
      const trimmed = reason.trim();
      if (!trimmed) {
        setReasonError('Please enter a reason before continuing.');
        return;
      }
      setReasonError(undefined);
      await onConfirm(trimmed);
      setReason('');
      return;
    }

    await onConfirm(reason.trim() || undefined);
    setReason('');
  }

  return (
    <Modal
      open={open}
      onClose={handleClose}
      title={title}
      description={description}
      size="sm"
      footer={
        <>
          <Button variant="secondary" onClick={handleClose} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button variant={variant} onClick={handleConfirm} loading={loading}>
            {confirmLabel}
          </Button>
        </>
      }
    >
      {requireReason ? (
        <FormField label={reasonLabel} htmlFor={reasonId} required error={reasonError}>
          <Textarea
            id={reasonId}
            value={reason}
            onChange={(e) => {
              setReason(e.target.value);
              if (reasonError) setReasonError(undefined);
            }}
            placeholder={reasonPlaceholder}
            error={reasonError}
            rows={3}
          />
        </FormField>
      ) : (
        <p className="text-sm text-slate-600">Are you sure you want to proceed with this action?</p>
      )}
    </Modal>
  );
}

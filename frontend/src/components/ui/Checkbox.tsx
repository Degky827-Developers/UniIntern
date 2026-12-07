import { forwardRef, useId, type InputHTMLAttributes } from 'react';
import { cn } from '@/lib/utils';

export interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string;
  description?: string;
  error?: string | boolean;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(
  ({ label, description, error, id, className, ...rest }, ref) => {
    const generatedId = useId();
    const inputId = id ?? generatedId;
    const hasError = Boolean(error);

    return (
      <div className={cn('flex items-start gap-2.5', className)}>
        <input
          ref={ref}
          id={inputId}
          type="checkbox"
          aria-invalid={hasError || undefined}
          className={cn(
            'mt-0.5 h-4 w-4 rounded border text-primary-600 focus:ring-2 focus:ring-offset-0 disabled:cursor-not-allowed disabled:opacity-50',
            hasError
              ? 'border-red-500 focus:ring-red-500/20'
              : 'border-slate-300 focus:ring-primary-500/20',
          )}
          {...rest}
        />
        {(label || description) && (
          <div className="text-sm leading-tight">
            {label && (
              <label htmlFor={inputId} className="cursor-pointer font-medium text-slate-800">
                {label}
              </label>
            )}
            {description && <p className="mt-0.5 text-xs text-slate-500">{description}</p>}
          </div>
        )}
      </div>
    );
  },
);

Checkbox.displayName = 'Checkbox';

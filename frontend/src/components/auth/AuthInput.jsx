import React from 'react';

export const AuthInput = React.forwardRef(function AuthInput(
  {
    id,
    label,
    icon: Icon,
    error,
    rightSlot,
    className = '',
    ...props
  },
  ref
) {
  const errorId = error ? `${id}-error` : undefined;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <label
          htmlFor={id}
          className="block text-xs font-semibold text-slate-800 uppercase tracking-wider"
        >
          {label}
        </label>
        {rightSlot}
      </div>
      <div className="relative">
        {Icon && (
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
            <Icon className="h-4 w-4" />
          </div>
        )}
        <input
          ref={ref}
          id={id}
          aria-invalid={Boolean(error)}
          aria-describedby={errorId}
          className={`w-full ${Icon ? 'pl-10' : 'pl-3.5'} pr-3.5 py-2.5 text-sm text-slate-900 bg-white border rounded-xl transition focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600 ${
            error ? 'border-red-400' : 'border-slate-200'
          } ${className}`}
          {...props}
        />
      </div>
      {error && (
        <p id={errorId} className="text-xs text-red-600" role="status">
          {error}
        </p>
      )}
    </div>
  );
});

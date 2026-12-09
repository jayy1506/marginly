import React, { useRef, useState } from 'react';
import { Eye, EyeOff, Lock } from 'lucide-react';

export const PasswordInput = React.forwardRef(
  ({ id, label, error, rightSlot, className = '', ...props }, forwardedRef) => {
    const [visible, setVisible] = useState(false);
    const localRef = useRef(null);
    const errorId = error ? `${id}-error` : undefined;

    const setRefs = (el) => {
      localRef.current = el;
      if (typeof forwardedRef === 'function') {
        forwardedRef(el);
      } else if (forwardedRef) {
        forwardedRef.current = el;
      }
    };

    const handleToggle = () => {
      setVisible((prev) => !prev);
      if (localRef.current && document.activeElement !== localRef.current) {
        localRef.current.focus({ preventScroll: true });
      }
    };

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
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
            <Lock className="h-4 w-4" />
          </div>
          <input
            id={id}
            ref={setRefs}
            type={visible ? 'text' : 'password'}
            aria-invalid={Boolean(error)}
            aria-describedby={errorId}
            className={`w-full pl-10 pr-11 py-2.5 text-sm text-slate-900 bg-white border rounded-xl transition focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600 ${
              error ? 'border-red-400' : 'border-slate-200'
            } ${className}`}
            {...props}
          />
          <button
            type="button"
            onClick={handleToggle}
            aria-label={visible ? 'Hide password' : 'Show password'}
            aria-pressed={visible}
            className="absolute inset-y-0 right-0 px-3 flex items-center justify-center text-slate-400 hover:text-slate-800 focus:outline-none focus:text-brand-600 rounded-r-xl"
          >
            {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        </div>
        {error && (
          <p id={errorId} className="text-xs text-red-600" role="status">
            {error}
          </p>
        )}
      </div>
    );
  }
);

PasswordInput.displayName = 'PasswordInput';

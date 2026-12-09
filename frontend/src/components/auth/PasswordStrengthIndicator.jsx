import React from 'react';
import { Check, Circle } from 'lucide-react';

export const PasswordStrengthIndicator = ({ password = '' }) => {
  const hasMinLen = password.length >= 8;
  const hasUpper = /[A-Z]/.test(password);
  const hasNumberOrSymbol = /[0-9!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?]/.test(password);

  const score = [hasMinLen, hasUpper, hasNumberOrSymbol, password.length >= 12].filter(Boolean).length;

  const barColors = ['bg-slate-200', 'bg-red-500', 'bg-amber-500', 'bg-brand-600', 'bg-brand-600'];
  const labels = ['Enter a password', 'Weak', 'Fair', 'Good', 'Strong'];

  return (
    <div className="space-y-2 pt-1" aria-live="polite">
      <div className="flex items-center justify-between text-[11px]">
        <span className="text-slate-500 font-medium">Password strength</span>
        <span className="font-semibold text-slate-900">{password ? labels[score] : 'Minimum 8 characters'}</span>
      </div>
      <div className="grid grid-cols-4 gap-1.5">
        {[1, 2, 3, 4].map((step) => (
          <div
            key={step}
            className={`h-1.5 rounded-full transition-colors ${
              password && score >= step ? barColors[score] : 'bg-slate-200'
            }`}
          />
        ))}
      </div>
      <ul className="space-y-1 text-[11px] text-slate-500 pt-0.5">
        <li className={`flex items-center space-x-1.5 ${hasMinLen ? 'text-brand-700 font-medium' : ''}`}>
          {hasMinLen ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Circle className="w-3 h-3" />}
          <span>At least 8 characters (required)</span>
        </li>
        <li className={`flex items-center space-x-1.5 ${hasUpper ? 'text-brand-700 font-medium' : ''}`}>
          {hasUpper ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Circle className="w-3 h-3" />}
          <span>Includes an uppercase letter (recommended)</span>
        </li>
        <li className={`flex items-center space-x-1.5 ${hasNumberOrSymbol ? 'text-brand-700 font-medium' : ''}`}>
          {hasNumberOrSymbol ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Circle className="w-3 h-3" />}
          <span>Includes a number or symbol (recommended)</span>
        </li>
      </ul>
    </div>
  );
};

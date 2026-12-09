import React from 'react';
import { AlertCircle, RotateCw } from 'lucide-react';

export const AuthErrorMessage = ({ message, variant = 'error', onRetry }) => {
  if (!message) return null;
  const isWarn = variant === 'warning';
  return (
    <div
      role="alert"
      className={`px-4 py-3 rounded-xl text-xs flex items-start justify-between gap-3 border ${
        isWarn
          ? 'bg-amber-50 border-amber-200 text-amber-900'
          : 'bg-red-50 border-red-200 text-red-700'
      }`}
    >
      <div className="flex items-start space-x-2.5">
        <AlertCircle
          className={`w-4 h-4 flex-shrink-0 mt-0.5 ${
            isWarn ? 'text-amber-600' : 'text-red-500'
          }`}
        />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className={`inline-flex items-center gap-1 font-semibold flex-shrink-0 px-2 py-1 rounded-lg border transition ${
            isWarn
              ? 'border-amber-300 text-amber-900 hover:bg-amber-100'
              : 'border-red-300 text-red-700 hover:bg-red-100'
          }`}
        >
          <RotateCw className="w-3 h-3" />
          <span>Retry</span>
        </button>
      )}
    </div>
  );
};

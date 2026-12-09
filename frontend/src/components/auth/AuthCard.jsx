import React from 'react';

export const AuthCard = ({ title, subtitle, children, footer }) => {
  return (
    <div className="bg-white border border-slate-200 rounded-2xl shadow-sm p-6 sm:p-8 space-y-6">
      <div className="space-y-1.5">
        <h2 className="font-display text-2xl font-bold tracking-tight text-slate-900">
          {title}
        </h2>
        {subtitle && (
          <p className="text-sm text-slate-500 leading-relaxed">{subtitle}</p>
        )}
      </div>
      {children}
      {footer && (
        <div className="pt-4 border-t border-slate-200 text-center space-y-2">
          {footer}
        </div>
      )}
    </div>
  );
};

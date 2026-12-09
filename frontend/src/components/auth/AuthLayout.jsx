import React from 'react';
import { AuthBrandPanel } from './AuthBrandPanel';

export const AuthLayout = ({ children }) => {
  return (
    <div className="min-h-[calc(100vh-4rem)] bg-slate-50 grid grid-cols-1 lg:grid-cols-12">
      <div className="lg:col-span-5">
        <AuthBrandPanel />
      </div>
      <div className="lg:col-span-7 flex items-center justify-center px-4 py-8 sm:px-8 lg:px-12">
        <div className="w-full max-w-md">{children}</div>
      </div>
    </div>
  );
};

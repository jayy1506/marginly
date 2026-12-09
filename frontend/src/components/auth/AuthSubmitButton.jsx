import React from 'react';
import { Loader2 } from 'lucide-react';

export const AuthSubmitButton = ({ loading, loadingText, children, disabled, ...props }) => {
  return (
    <button
      type="submit"
      disabled={loading || disabled}
      className="w-full py-2.5 px-4 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm transition shadow-sm flex items-center justify-center space-x-2 disabled:opacity-55 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-brand-600"
      {...props}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin" />}
      <span>{loading ? loadingText : children}</span>
    </button>
  );
};

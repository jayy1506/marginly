import React from 'react';

export function getEmailInitials(email) {
  if (!email || typeof email !== 'string') return 'U';
  const localPart = email.split('@')[0].trim();
  if (!localPart) return 'U';
  return localPart.slice(0, 2).toUpperCase();
}

export const ProfileAvatar = React.forwardRef(function ProfileAvatar(
  { email, size = 'md', asButton = false, className = '', ...props },
  ref
) {
  const initials = getEmailInitials(email);
  const sizeClass = size === 'sm' ? 'w-9 h-9 text-xs' : 'w-10 h-10 text-sm';

  if (asButton) {
    return (
      <button
        ref={ref}
        type="button"
        className={`${sizeClass} rounded-full bg-brand-600 hover:bg-brand-700 text-white font-bold uppercase tracking-wide flex items-center justify-center shadow-sm transition hover:ring-2 hover:ring-brand-200 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-brand-600 select-none ${className}`}
        {...props}
      >
        <span aria-hidden="true">{initials}</span>
      </button>
    );
  }

  return (
    <div
      ref={ref}
      aria-hidden="true"
      className={`${sizeClass} rounded-full bg-brand-600 text-white font-bold uppercase tracking-wide flex items-center justify-center flex-shrink-0 select-none ${className}`}
      {...props}
    >
      <span>{initials}</span>
    </div>
  );
});

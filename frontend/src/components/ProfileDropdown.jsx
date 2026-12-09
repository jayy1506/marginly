import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { BookOpen, CircleHelp, LogOut } from 'lucide-react';
import { ProfileAvatar } from './ProfileAvatar';

export const ProfileDropdown = ({ user, isAdmin, onLogout }) => {
  const [open, setOpen] = useState(false);
  const containerRef = useRef(null);
  const triggerRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) return;

    const handleOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    };

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    };

    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  const handleLogoutClick = async () => {
    setOpen(false);
    await onLogout();
    navigate('/login', { replace: true });
  };

  const roleLabel = isAdmin ? 'Administrator' : 'Author';

  return (
    <div ref={containerRef} className="relative">
      <ProfileAvatar
        ref={triggerRef}
        email={user?.email}
        asButton
        aria-label="Open account menu"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
      />

      {open && (
        <div
          role="menu"
          aria-label="Account menu"
          className="absolute right-0 mt-2 w-72 sm:w-80 max-w-[calc(100vw-2rem)] bg-white rounded-2xl border border-slate-200 shadow-xl z-[60] divide-y divide-slate-100 origin-top-right transition-all duration-150"
        >
          {/* Account Information */}
          <div className="p-4 flex items-center space-x-3">
            <ProfileAvatar email={user?.email} />
            <div className="min-w-0 flex-1">
              <p className="text-[11px] font-medium text-slate-500">Signed in as</p>
              <p className="text-sm font-semibold text-slate-900 truncate" title={user?.email || ''}>
                {user?.email || 'Authenticated User'}
              </p>
              <span
                className={`inline-block mt-1 text-[10px] font-bold px-2 py-0.5 rounded-full ${
                  isAdmin ? 'bg-purple-100 text-purple-800' : 'bg-brand-50 text-brand-700'
                }`}
              >
                {roleLabel}
              </span>
            </div>
          </div>

          {/* Navigation Options */}
          <div className="py-1.5" role="none">
            <Link
              to="/help"
              role="menuitem"
              onClick={() => setOpen(false)}
              className="flex items-center space-x-2.5 px-4 py-2.5 text-sm text-slate-700 hover:bg-slate-50 hover:text-brand-600 transition focus:outline-none focus:bg-slate-50"
            >
              <CircleHelp className="w-4 h-4 text-slate-400" />
              <span>Help &amp; Support</span>
            </Link>
            <Link
              to="/documentation"
              role="menuitem"
              onClick={() => setOpen(false)}
              className="flex items-center space-x-2.5 px-4 py-2.5 text-sm text-slate-700 hover:bg-slate-50 hover:text-brand-600 transition focus:outline-none focus:bg-slate-50"
            >
              <BookOpen className="w-4 h-4 text-slate-400" />
              <span>Documentation</span>
            </Link>
          </div>

          {/* Account Action */}
          <div className="py-1.5" role="none">
            <button
              type="button"
              role="menuitem"
              onClick={handleLogoutClick}
              className="w-full flex items-center space-x-2.5 px-4 py-2.5 text-sm font-medium text-red-600 hover:bg-red-50 transition focus:outline-none focus:bg-red-50 text-left"
            >
              <LogOut className="w-4 h-4 text-red-500" />
              <span>Log out</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

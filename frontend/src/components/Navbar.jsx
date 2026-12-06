import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { BookOpen, LogOut, PlusCircle, LayoutDashboard, Shield, Menu, X, CheckCircle2 } from 'lucide-react';

export const Navbar = () => {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <nav className="bg-white border-b border-slate-200 sticky top-0 z-50 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          {/* Brand Logo */}
          <div className="flex items-center space-x-3">
            <Link to="/" className="flex items-center space-x-2.5">
              <div className="w-9 h-9 rounded-xl bg-brand-600 flex items-center justify-center text-white shadow-md shadow-brand-500/20">
                <BookOpen className="w-5 h-5" />
              </div>
              <span className="text-xl font-bold tracking-tight text-slate-900">
                Margin<span className="text-brand-600">ly</span>
              </span>
            </Link>
          </div>

          {/* Desktop Navigation */}
          <div className="hidden md:flex items-center space-x-6">
            <Link to="/services" className="text-slate-600 hover:text-brand-600 text-xs font-semibold uppercase tracking-wider transition">
              Services
            </Link>
            <Link to="/tools" className="text-slate-600 hover:text-brand-600 text-xs font-semibold uppercase tracking-wider transition">
              Free Tools
            </Link>
            <Link to="/resources" className="text-slate-600 hover:text-brand-600 text-xs font-semibold uppercase tracking-wider transition">
              Resources
            </Link>
            <Link to="/institutional" className="text-slate-600 hover:text-brand-600 text-xs font-semibold uppercase tracking-wider transition">
              Institutions
            </Link>

            {user ? (
              <>
                {/* Admin Role: Access to Admin Operations & Author Portal */}
                {isAdmin ? (
                  <div className="flex items-center space-x-2.5">
                    <Link
                      to="/admin"
                      className="flex items-center space-x-1.5 text-xs font-bold text-purple-800 bg-purple-100 hover:bg-purple-200 border border-purple-300 px-3 py-1.5 rounded-lg shadow-sm transition"
                    >
                      <Shield className="w-3.5 h-3.5 text-purple-700" />
                      <span>Admin Operations</span>
                    </Link>
                    <Link
                      to="/dashboard"
                      className="flex items-center space-x-1.5 text-xs font-medium text-slate-700 hover:text-brand-600 bg-slate-100 hover:bg-slate-200 px-3 py-1.5 rounded-lg transition"
                    >
                      <LayoutDashboard className="w-3.5 h-3.5 text-slate-500" />
                      <span>Author View</span>
                    </Link>
                    <Link
                      to="/new-request"
                      className="flex items-center space-x-1.5 text-xs font-medium text-brand-600 hover:text-brand-700 bg-brand-50 hover:bg-brand-100 px-3 py-1.5 rounded-lg transition"
                    >
                      <PlusCircle className="w-3.5 h-3.5" />
                      <span>New Submission</span>
                    </Link>
                  </div>
                ) : (
                  /* Standard Author Role: User Panel Only */
                  <div className="flex items-center space-x-3">
                    <Link
                      to="/dashboard"
                      className="flex items-center space-x-1.5 text-xs font-bold text-slate-700 hover:text-brand-600 transition"
                    >
                      <LayoutDashboard className="w-4 h-4 text-slate-500" />
                      <span>My Submissions</span>
                    </Link>
                    <Link
                      to="/new-request"
                      className="flex items-center space-x-1.5 text-xs font-bold text-brand-600 hover:text-brand-700 bg-brand-50 hover:bg-brand-100 px-3.5 py-1.5 rounded-lg transition"
                    >
                      <PlusCircle className="w-3.5 h-3.5" />
                      <span>Submit Research</span>
                    </Link>
                  </div>
                )}

                <div className="h-6 w-px bg-slate-200"></div>

                <div className="flex items-center space-x-3">
                  <div className="text-right">
                    <p className="text-xs font-semibold text-slate-800">{user.name}</p>
                    <span className={`inline-block text-[10px] font-bold px-1.5 py-0.2 rounded ${
                      isAdmin ? 'bg-purple-100 text-purple-800' : 'bg-slate-100 text-slate-600'
                    }`}>
                      {isAdmin ? 'Administrator' : 'Author'}
                    </span>
                  </div>
                  <button
                    onClick={handleLogout}
                    title="Sign Out"
                    className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition"
                  >
                    <LogOut className="w-4 h-4" />
                  </button>
                </div>
              </>
            ) : (
              <div className="flex items-center space-x-3">
                <Link
                  to="/login"
                  className="text-xs font-bold text-slate-700 hover:text-brand-600 px-3 py-2 rounded-lg transition"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="text-xs font-bold text-white bg-brand-600 hover:bg-brand-700 px-4 py-2 rounded-lg shadow-sm hover:shadow transition"
                >
                  Get Started
                </Link>
              </div>
            )}
          </div>

          {/* Mobile hamburger */}
          <div className="flex md:hidden items-center">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2 text-slate-600 hover:text-slate-900 rounded-md"
            >
              {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-slate-200 bg-white px-4 pt-2 pb-4 space-y-2">
          <Link to="/" onClick={() => setMobileMenuOpen(false)} className="block py-2 text-slate-700 text-xs font-semibold">Services & Pricing</Link>
          {user ? (
            <>
              {isAdmin ? (
                <>
                  <Link to="/admin" onClick={() => setMobileMenuOpen(false)} className="block py-2 text-purple-800 font-bold bg-purple-50 px-3 rounded-lg text-xs">🛡️ Admin Portal</Link>
                  <Link to="/dashboard" onClick={() => setMobileMenuOpen(false)} className="block py-2 text-slate-700 font-medium px-3 text-xs">Author View</Link>
                  <Link to="/new-request" onClick={() => setMobileMenuOpen(false)} className="block py-2 text-brand-600 font-medium px-3 text-xs">Submit Manuscript</Link>
                </>
              ) : (
                <>
                  <Link to="/dashboard" onClick={() => setMobileMenuOpen(false)} className="block py-2 text-slate-700 font-medium px-3 text-xs">My Submissions</Link>
                  <Link to="/new-request" onClick={() => setMobileMenuOpen(false)} className="block py-2 text-brand-600 font-medium px-3 text-xs">Submit Manuscript</Link>
                </>
              )}
              <div className="pt-2 border-t border-slate-100 flex justify-between items-center">
                <span className="text-xs text-slate-500">{user.email}</span>
                <button onClick={() => { handleLogout(); setMobileMenuOpen(false); }} className="text-xs text-red-600 font-medium">Logout</button>
              </div>
            </>
          ) : (
            <div className="pt-2 border-t border-slate-100 space-y-2">
              <Link to="/login" onClick={() => setMobileMenuOpen(false)} className="block w-full text-center py-2 text-xs text-slate-700 border border-slate-300 rounded-lg">Sign In</Link>
              <Link to="/register" onClick={() => setMobileMenuOpen(false)} className="block w-full text-center py-2 text-xs text-white bg-brand-600 rounded-lg">Get Started</Link>
            </div>
          )}
        </div>
      )}
    </nav>
  );
};

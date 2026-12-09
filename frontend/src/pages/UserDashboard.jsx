import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { requestsApi } from '../api/requests';
import { getApiErrorInfo } from '../lib/authErrors';
import { 
  FileText, 
  BookOpen, 
  GraduationCap, 
  BarChart2, 
  PlusCircle, 
  ArrowRight, 
  Clock, 
  AlertCircle, 
  ShieldCheck,
  CreditCard,
  Download,
  Shield
} from 'lucide-react';

export const UserDashboard = () => {
  const { user, isAdmin, isEmailVerified, resendVerification } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [error, setError] = useState('');
  const [verificationSent, setVerificationSent] = useState(false);

  const fetchRequests = useCallback(async ({ silent = false } = {}) => {
    try {
      const data = await requestsApi.getMyRequests();
      setRequests(data);
      setError('');
    } catch (err) {
      if (!silent) {
        setError(getApiErrorInfo(err, 'Failed to load your requests.').message);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRequests();
  }, [fetchRequests]);

  useEffect(() => {
    const hasActive = requests.some((r) => !['delivered', 'rejected', 'paid'].includes(r.status));
    const onFocus = () => {
      if (!document.hidden) fetchRequests({ silent: true });
    };
    window.addEventListener('focus', onFocus);
    let timer = null;
    if (hasActive) {
      timer = setInterval(() => {
        if (!document.hidden) fetchRequests({ silent: true });
      }, 20000);
    }
    return () => {
      window.removeEventListener('focus', onFocus);
      if (timer) clearInterval(timer);
    };
  }, [requests, fetchRequests]);

  const getServiceIcon = (type) => {
    switch (type) {
      case 'article': return <FileText className="w-5 h-5 text-blue-600" />;
      case 'journal_paper': return <BookOpen className="w-5 h-5 text-indigo-600" />;
      case 'thesis': return <GraduationCap className="w-5 h-5 text-purple-600" />;
      case 'project': return <BarChart2 className="w-5 h-5 text-emerald-600" />;
      default: return <FileText className="w-5 h-5 text-slate-600" />;
    }
  };

  const getStatusBadge = (status) => {
    const map = {
      submitted: { label: 'Under Review', bg: 'bg-amber-50 text-amber-700 border-amber-200' },
      approved: { label: 'Approved (Ready in ~24h)', bg: 'bg-blue-50 text-blue-700 border-blue-200' },
      rejected: { label: 'Not Accepted', bg: 'bg-red-50 text-red-700 border-red-200' },
      quoted: { label: 'Quote Issued', bg: 'bg-purple-50 text-purple-700 border-purple-200 font-bold' },
      in_progress: { label: 'Editing in Progress', bg: 'bg-cyan-50 text-cyan-700 border-cyan-200 font-bold' },
      ready: { label: 'Ready (Payment Required)', bg: 'bg-indigo-50 text-indigo-700 border-indigo-200 font-bold' },
      payment_submitted: { label: 'UTR Submitted (Verifying)', bg: 'bg-orange-50 text-orange-700 border-orange-200 font-bold' },
      paid: { label: 'Paid & Unlocked', bg: 'bg-emerald-50 text-emerald-700 border-emerald-200 font-bold' },
      delivered: { label: 'Delivered', bg: 'bg-emerald-50 text-emerald-700 border-emerald-200 font-bold' },
    };
    const conf = map[status] || { label: status, bg: 'bg-slate-100 text-slate-700 border-slate-200' };
    return (
      <span className={`inline-block px-2.5 py-0.5 text-xs rounded-full border ${conf.bg}`}>
        {conf.label}
      </span>
    );
  };

  const filteredRequests = requests.filter((r) => {
    if (filter === 'all') return true;
    if (filter === 'action_required') return ['ready', 'quoted'].includes(r.status);
    if (filter === 'in_progress') return ['approved', 'in_progress', 'payment_submitted'].includes(r.status);
    if (filter === 'delivered') return ['paid', 'delivered'].includes(r.status);
    return r.status === filter;
  });

  return (
    <div className="max-w-6xl mx-auto px-4 py-10 sm:px-6">
      {/* Admin Switcher Banner if user is admin */}
      {isAdmin && (
        <div className="mb-6 p-4 bg-purple-50 border border-purple-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-purple-900 shadow-sm">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-purple-200/60 rounded-lg text-purple-800">
              <Shield className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-purple-700">Administrator Full Access Active</p>
              <p className="text-sm font-medium">Viewing Researcher Submissions. Switch to editorial operations to manage queue.</p>
            </div>
          </div>
          <Link
            to="/admin"
            className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 text-xs font-bold bg-purple-700 hover:bg-purple-800 text-white rounded-lg transition shadow-sm whitespace-nowrap self-start sm:self-auto"
          >
            <span>Open Admin Portal</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      )}

      {/* Email Verification Warning */}
      {!isEmailVerified && (
        <div className="mb-6 p-4 bg-amber-50 border border-amber-300 rounded-xl text-amber-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs shadow-sm">
          <div className="flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 text-amber-600 flex-shrink-0" />
            <span>Please verify your email address to submit new research requests and unlock deliverables.</span>
          </div>
          <button
            onClick={async () => { await resendVerification(); setVerificationSent(true); }}
            disabled={verificationSent}
            className="font-bold underline text-amber-900 hover:text-amber-950"
          >
            {verificationSent ? "Verification Link Sent ✓" : "Resend Link"}
          </button>
        </div>
      )}

      {/* Header and New Submission Button */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">Researcher Portal</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Track manuscript editing, pricing quotes, UTR payments, and final deliverables.
          </p>
        </div>
        <Link
          to="/new-request"
          className="inline-flex items-center space-x-2 bg-brand-600 hover:bg-brand-700 text-white font-semibold px-4 py-2.5 rounded-xl shadow-sm text-xs sm:text-sm transition"
        >
          <PlusCircle className="w-4 h-4" />
          <span>New Submission</span>
        </Link>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-xs flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex space-x-2 border-b border-slate-200 mb-6 overflow-x-auto pb-2">
        {[
          { key: 'all', label: 'All Submissions' },
          { key: 'action_required', label: 'Awaiting Action / Payment' },
          { key: 'in_progress', label: 'In Editorial Progress' },
          { key: 'delivered', label: 'Paid & Delivered' },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => setFilter(tab.key)}
            className={`px-3.5 py-1.5 text-xs font-semibold rounded-lg transition whitespace-nowrap ${
              filter === tab.key
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-20 text-center">
          <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-brand-600 mx-auto"></div>
          <p className="text-xs text-slate-500 mt-3">Loading your research submissions...</p>
        </div>
      ) : filteredRequests.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center">
          <FileText className="w-12 h-12 text-slate-300 mx-auto mb-4" />
          <h3 className="text-base font-bold text-slate-800">No submissions found</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto mt-1 mb-6">
            You haven't submitted any research manuscripts under this filter yet.
          </p>
          <Link
            to="/new-request"
            className="inline-flex items-center space-x-2 bg-brand-50 text-brand-700 hover:bg-brand-100 font-semibold px-4 py-2 rounded-lg text-xs transition"
          >
            <PlusCircle className="w-4 h-4" />
            <span>Submit a Manuscript</span>
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredRequests.map((req) => (
            <div
              key={req.id}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition flex flex-col md:flex-row md:items-center justify-between gap-4"
            >
              <div className="flex items-start space-x-4">
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-100 flex-shrink-0 mt-0.5">
                  {getServiceIcon(req.service_type)}
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2 mb-1.5">
                    <span className="text-xs font-black uppercase tracking-wider text-brand-700 bg-brand-50 px-2 py-0.5 rounded border border-brand-200">
                      {req.order_ref}
                    </span>
                    <span className="text-xs font-semibold text-slate-400 capitalize">
                      • {req.service_type.replace('_', ' ')}
                    </span>
                    {getStatusBadge(req.status)}
                  </div>
                  <h3 className="text-base font-bold text-slate-900 leading-snug">
                    <Link to={`/requests/${req.id}`} className="hover:text-brand-600 transition">
                      {req.title}
                    </Link>
                  </h3>
                  <div className="flex flex-wrap items-center gap-y-1 gap-x-4 text-xs text-slate-500 mt-2">
                    <span>Submitted: <strong className="text-slate-700">{new Date(req.created_at).toLocaleDateString()}</strong></span>
                    {req.ready_at && ['approved', 'quoted', 'in_progress'].includes(req.status) && (
                      <span className="text-blue-600 font-semibold flex items-center space-x-1">
                        <Clock className="w-3.5 h-3.5" />
                        <span>Ready in ~24h</span>
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {/* Action Column */}
              <div className="flex items-center justify-between md:justify-end gap-3 pt-3 md:pt-0 border-t md:border-t-0 border-slate-100">
                <div className="text-left md:text-right">
                  <span className="text-[10px] uppercase font-semibold text-slate-400 block">Editorial Fee</span>
                  <span className="text-sm font-bold text-slate-900">
                    {req.price ? `₹${req.price.toLocaleString()}` : 'Quote Pending'}
                  </span>
                </div>

                <Link
                  to={`/requests/${req.id}`}
                  className={`inline-flex items-center space-x-1 px-4 py-2 rounded-lg text-xs font-semibold transition ${
                    req.status === 'ready'
                      ? 'bg-brand-600 hover:bg-brand-700 text-white shadow-sm'
                      : req.status === 'paid'
                      ? 'bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm'
                      : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                  }`}
                >
                  <span>
                    {req.status === 'ready' ? 'Pay & Preview' : req.status === 'paid' ? 'Download' : 'View Track'}
                  </span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

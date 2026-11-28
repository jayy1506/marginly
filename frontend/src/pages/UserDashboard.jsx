import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { requestsApi } from '../api/requests';
import { FileText, GraduationCap, BarChart2, PlusCircle, ArrowRight, Clock, AlertCircle, Shield } from 'lucide-react';

export const UserDashboard = () => {
  const { user, isAdmin } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchRequests = async () => {
      try {
        const data = await requestsApi.getMyRequests();
        setRequests(data);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load your requests.');
      } finally {
        setLoading(false);
      }
    };
    fetchRequests();
  }, []);

  const getServiceIcon = (type) => {
    switch (type) {
      case 'article': return <FileText className="w-5 h-5 text-blue-600" />;
      case 'thesis': return <GraduationCap className="w-5 h-5 text-purple-600" />;
      case 'project': return <BarChart2 className="w-5 h-5 text-emerald-600" />;
      default: return <FileText className="w-5 h-5 text-slate-600" />;
    }
  };

  const getStatusBadge = (status) => {
    const map = {
      submitted: { label: 'Under Preliminary Review', bg: 'bg-amber-50 text-amber-700 border-amber-200' },
      accepted: { label: 'Accepted by Reviewer', bg: 'bg-blue-50 text-blue-700 border-blue-200' },
      rejected: { label: 'Not Accepted', bg: 'bg-red-50 text-red-700 border-red-200' },
      price_set: { label: 'Quote Ready (Action Required)', bg: 'bg-purple-50 text-purple-700 border-purple-200 font-bold' },
      paid: { label: 'Payment Confirmed', bg: 'bg-indigo-50 text-indigo-700 border-indigo-200' },
      in_progress: { label: 'Editing In Progress', bg: 'bg-cyan-50 text-cyan-700 border-cyan-200' },
      delivered: { label: 'Delivered (Download Ready)', bg: 'bg-emerald-50 text-emerald-700 border-emerald-200 font-bold' },
      completed: { label: 'Completed', bg: 'bg-slate-100 text-slate-700 border-slate-300' },
    };
    const conf = map[status] || { label: status, bg: 'bg-slate-100 text-slate-700 border-slate-200' };
    return (
      <span className={`inline-block px-2.5 py-1 text-xs rounded-full border ${conf.bg}`}>
        {conf.label}
      </span>
    );
  };

  const filteredRequests = requests.filter((r) => {
    if (filter === 'all') return true;
    if (filter === 'action_required') return r.status === 'price_set';
    if (filter === 'in_progress') return ['paid', 'in_progress'].includes(r.status);
    if (filter === 'delivered') return ['delivered', 'completed'].includes(r.status);
    return r.status === filter;
  });

  return (
    <div className="max-w-6xl mx-auto px-4 py-10 sm:px-6">
      {isAdmin && (
        <div className="mb-6 p-4 bg-purple-50 border border-purple-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-purple-900 shadow-sm">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-purple-200/60 rounded-lg text-purple-800">
              <Shield className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-purple-700">Administrator Full Access Active</p>
              <p className="text-sm font-medium">You are viewing the Author / Researcher Submissions panel. Switch to manage all academic queues.</p>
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

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">Author Submissions</h1>
          <p className="text-sm text-slate-500 mt-1">Track manuscript reviews, pricing quotes, and editorial deliverables</p>
        </div>
        <Link
          to="/new-request"
          className="inline-flex items-center space-x-2 bg-brand-600 hover:bg-brand-700 text-white font-semibold px-4 py-2.5 rounded-xl shadow-sm text-sm transition"
        >
          <PlusCircle className="w-4 h-4" />
          <span>New Submission</span>
        </Link>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-red-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex space-x-2 border-b border-slate-200 mb-6 overflow-x-auto pb-2">
        {[
          { key: 'all', label: 'All Submissions' },
          { key: 'action_required', label: 'Awaiting Payment' },
          { key: 'in_progress', label: 'In Progress' },
          { key: 'delivered', label: 'Delivered' },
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
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      #{req.id} • {req.service_type}
                    </span>
                    {getStatusBadge(req.status)}
                  </div>
                  <h3 className="text-base font-bold text-slate-900 leading-snug">
                    <Link to={`/requests/${req.id}`} className="hover:text-brand-600 transition">
                      {req.title}
                    </Link>
                  </h3>
                  <div className="flex flex-wrap items-center gap-y-1 gap-x-4 text-xs text-slate-500 mt-2">
                    <span>Field: <strong className="text-slate-700">{req.research_area}</strong></span>
                    <span>Files attached: <strong className="text-slate-700">{req.file_count}</strong></span>
                    <span>Submitted: <strong className="text-slate-700">{new Date(req.created_at).toLocaleDateString()}</strong></span>
                  </div>
                </div>
              </div>

              {/* Action column */}
              <div className="flex items-center justify-between md:justify-end gap-3 pt-3 md:pt-0 border-t md:border-t-0 border-slate-100">
                <div className="text-left md:text-right">
                  <span className="text-[10px] uppercase font-semibold text-slate-400 block">Editorial Fee</span>
                  <span className="text-sm font-bold text-slate-800">
                    {req.price ? `₹${req.price.toLocaleString()}` : 'Quote Pending'}
                  </span>
                </div>

                <Link
                  to={`/requests/${req.id}`}
                  className={`inline-flex items-center space-x-1 px-4 py-2 rounded-lg text-xs font-semibold transition ${
                    req.status === 'price_set'
                      ? 'bg-purple-600 hover:bg-purple-700 text-white shadow-sm'
                      : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                  }`}
                >
                  <span>{req.status === 'price_set' ? 'Pay Now' : 'View Track'}</span>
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

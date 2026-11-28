import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../api/admin';
import {
  Shield,
  Search,
  Filter,
  FileText,
  Clock,
  CreditCard,
  PlayCircle,
  Send,
  AlertCircle,
  Eye,
  CheckCircle2,
  XCircle
} from 'lucide-react';

export const AdminDashboard = () => {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [trackFilter, setTrackFilter] = useState('');
  const [error, setError] = useState('');

  const fetchRequests = async () => {
    setLoading(true);
    try {
      const params = {};
      if (statusFilter) params.status = statusFilter;
      if (trackFilter) params.service_type = trackFilter;
      if (search) params.search = search;
      const data = await adminApi.getRequests(params);
      setRequests(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load administrative request queue.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRequests();
  }, [statusFilter, trackFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchRequests();
  };

  // Metrics
  const totalCount = requests.length;
  const pendingCount = requests.filter((r) => r.status === 'submitted').length;
  const awaitingPaymentCount = requests.filter((r) => r.status === 'price_set').length;
  const inProgressCount = requests.filter((r) => ['paid', 'in_progress'].includes(r.status)).length;
  const deliveredCount = requests.filter((r) => ['delivered', 'completed'].includes(r.status)).length;

  const getStatusBadge = (status) => {
    const map = {
      submitted: { label: 'Needs Review', bg: 'bg-amber-100 text-amber-800' },
      accepted: { label: 'Accepted', bg: 'bg-blue-100 text-blue-800' },
      rejected: { label: 'Rejected', bg: 'bg-red-100 text-red-800' },
      price_set: { label: 'Quote Sent', bg: 'bg-purple-100 text-purple-800 font-semibold' },
      paid: { label: 'Paid', bg: 'bg-indigo-100 text-indigo-800 font-semibold' },
      in_progress: { label: 'In Progress', bg: 'bg-cyan-100 text-cyan-800 font-semibold' },
      delivered: { label: 'Delivered', bg: 'bg-emerald-100 text-emerald-800 font-semibold' },
      completed: { label: 'Completed', bg: 'bg-slate-200 text-slate-800' },
    };
    const c = map[status] || { label: status, bg: 'bg-slate-100 text-slate-700' };
    return (
      <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${c.bg}`}>
        {c.label}
      </span>
    );
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6">
      {/* Header banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <div className="inline-flex items-center space-x-1.5 bg-purple-100 text-purple-800 text-xs font-bold px-3 py-1 rounded-full mb-2">
            <Shield className="w-3.5 h-3.5" />
            <span>Anonymous Editorial Management Portal</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
            Academic Submission Queue
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Review incoming research papers, evaluate complexity, issue quotes, and upload final deliverables.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Link
            to="/dashboard"
            className="inline-flex items-center space-x-1.5 px-3.5 py-2 text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 rounded-lg border border-slate-300 shadow-sm transition"
          >
            <span>View User Panel</span>
            <Eye className="w-3.5 h-3.5 text-slate-500" />
          </Link>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3.5 mb-8">
        <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-[11px] font-semibold text-slate-400 uppercase">Total Queue</span>
          <p className="text-2xl font-black text-slate-900 mt-1">{totalCount}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-amber-200 bg-amber-50/30 shadow-sm">
          <span className="text-[11px] font-semibold text-amber-700 uppercase flex items-center space-x-1">
            <Clock className="w-3.5 h-3.5" />
            <span>Needs Review</span>
          </span>
          <p className="text-2xl font-black text-amber-900 mt-1">{pendingCount}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-purple-200 bg-purple-50/30 shadow-sm">
          <span className="text-[11px] font-semibold text-purple-700 uppercase flex items-center space-x-1">
            <CreditCard className="w-3.5 h-3.5" />
            <span>Awaiting Payment</span>
          </span>
          <p className="text-2xl font-black text-purple-900 mt-1">{awaitingPaymentCount}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-cyan-200 bg-cyan-50/30 shadow-sm">
          <span className="text-[11px] font-semibold text-cyan-700 uppercase flex items-center space-x-1">
            <PlayCircle className="w-3.5 h-3.5" />
            <span>Active Reviews</span>
          </span>
          <p className="text-2xl font-black text-cyan-900 mt-1">{inProgressCount}</p>
        </div>
        <div className="bg-white p-4 rounded-xl border border-emerald-200 bg-emerald-50/30 shadow-sm col-span-2 lg:col-span-1">
          <span className="text-[11px] font-semibold text-emerald-700 uppercase flex items-center space-x-1">
            <Send className="w-3.5 h-3.5" />
            <span>Delivered</span>
          </span>
          <p className="text-2xl font-black text-emerald-900 mt-1">{deliveredCount}</p>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm mb-6 flex flex-col md:flex-row gap-3 items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="flex-1 w-full md:w-auto relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by manuscript title, discipline, author email..."
            className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg pl-9 pr-4 py-2 focus:outline-none focus:ring-1 focus:ring-brand-500"
          />
        </form>

        <div className="flex flex-wrap gap-2 w-full md:w-auto">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 font-medium"
          >
            <option value="">All Statuses</option>
            <option value="submitted">Submitted (Needs Action)</option>
            <option value="accepted">Accepted</option>
            <option value="price_set">Price Set / Awaiting Payment</option>
            <option value="paid">Paid</option>
            <option value="in_progress">In Progress</option>
            <option value="delivered">Delivered</option>
            <option value="completed">Completed</option>
            <option value="rejected">Rejected</option>
          </select>

          <select
            value={trackFilter}
            onChange={(e) => setTrackFilter(e.target.value)}
            className="text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 font-medium"
          >
            <option value="">All Tracks</option>
            <option value="article">Article</option>
            <option value="thesis">Thesis</option>
            <option value="project">Project</option>
          </select>

          <button
            onClick={fetchRequests}
            className="px-3.5 py-2 bg-slate-800 hover:bg-slate-900 text-white rounded-lg text-xs font-semibold transition"
          >
            Filter
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-red-500" />
          <span>{error}</span>
        </div>
      )}

      {/* Queue Table */}
      {loading ? (
        <div className="py-20 text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-600 mx-auto"></div>
          <p className="text-xs text-slate-500 mt-2">Refreshing submissions queue...</p>
        </div>
      ) : requests.length === 0 ? (
        <div className="bg-white p-12 rounded-xl border border-slate-200 text-center text-slate-500 text-sm">
          No submissions match the selected criteria.
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold uppercase tracking-wider">
                  <th className="py-3.5 px-4">ID</th>
                  <th className="py-3.5 px-4">Manuscript & Discipline</th>
                  <th className="py-3.5 px-4">Track</th>
                  <th className="py-3.5 px-4">Author Contact</th>
                  <th className="py-3.5 px-4">Files</th>
                  <th className="py-3.5 px-4">Fee / Quote</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4 text-right">Review Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {requests.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/80 transition">
                    <td className="py-3.5 px-4 font-mono font-bold text-slate-700">#{r.id}</td>
                    <td className="py-3.5 px-4 max-w-xs">
                      <Link to={`/admin/requests/${r.id}`} className="font-bold text-slate-900 hover:text-brand-600 line-clamp-1">
                        {r.title}
                      </Link>
                      <span className="text-[11px] text-slate-400 block mt-0.5">{r.research_area}</span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="uppercase font-semibold text-slate-600 bg-slate-100 px-2 py-0.5 rounded text-[10px]">
                        {r.service_type}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 font-medium text-slate-700">{r.contact_email}</td>
                    <td className="py-3.5 px-4">
                      <span className="font-semibold text-slate-700">{r.files.length}</span>
                      <span className="text-slate-400 text-[10px] ml-1">files</span>
                    </td>
                    <td className="py-3.5 px-4 font-semibold text-slate-900">
                      {r.price ? `₹${r.price.toLocaleString()}` : <span className="text-amber-600 text-[11px]">Unset</span>}
                    </td>
                    <td className="py-3.5 px-4">{getStatusBadge(r.status)}</td>
                    <td className="py-3.5 px-4 text-right">
                      <Link
                        to={`/admin/requests/${r.id}`}
                        className="inline-flex items-center space-x-1 px-3 py-1.5 bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold rounded-lg text-xs transition"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>Manage</span>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

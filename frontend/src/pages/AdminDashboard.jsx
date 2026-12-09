import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../api/admin';
import { resolveApiUrl } from '../api/client';
import { DeliverablesUploadModal } from '../components/DeliverablesUploadModal';
import {
  Shield,
  Search,
  FileText,
  Clock,
  CreditCard,
  PlayCircle,
  Send,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Upload,
  Settings,
  List,
  Eye,
  RefreshCw,
  ExternalLink,
  Download,
  X,
  Loader2,
  Copy,
  Check,
  Users
} from 'lucide-react';

export const AdminDashboard = () => {
  const [activeTab, setActiveTab] = useState('queue'); // 'queue', 'payments', 'audit', 'settings'
  const [requests, setRequests] = useState([]);
  const [payments, setPayments] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [settingsData, setSettingsData] = useState({ upi_id: '', upi_qr_url: '', ready_expiry_days: 7 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Queue filters
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [trackFilter, setTrackFilter] = useState('');

  // Action Modals
  const [quoteModal, setQuoteModal] = useState({ open: false, reqId: null, price: '', deadline: '' });
  const [rejectModal, setRejectModal] = useState({ open: false, reqId: null, reason: '' });
  const [deliverablesModal, setDeliverablesModal] = useState({ open: false, reqId: null, pdfFile: null, docxFile: null });
  const [paymentRejectModal, setPaymentRejectModal] = useState({ open: false, paymentId: null, reason: '' });
  const [paymentVerifyModal, setPaymentVerifyModal] = useState({
    open: false,
    paymentId: null,
    utr: '',
    expectedAmount: 0,
    claimedAmount: 0,
    priorReceived: 0,
    screenshotUrl: null,
    receivedAmount: '',
    bankRef: '',
    txDate: '',
    reviewNote: '',
    bankConfirmed: false,
  });
  const [paymentsLoading, setPaymentsLoading] = useState(false);
  const [paymentsError, setPaymentsError] = useState('');
  const [paymentSearch, setPaymentSearch] = useState('');
  const [paymentStatusFilter, setPaymentStatusFilter] = useState('');
  const [paymentDateFrom, setPaymentDateFrom] = useState('');
  const [paymentDateTo, setPaymentDateTo] = useState('');
  const [copiedUtrId, setCopiedUtrId] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [customersLoading, setCustomersLoading] = useState(false);
  const [customersError, setCustomersError] = useState('');
  const [customerSearch, setCustomerSearch] = useState('');
  const [detailModal, setDetailModal] = useState({ open: false, loading: false, error: '', data: null });

  const handleOpenDetailModal = async (reqId) => {
    setDetailModal({ open: true, loading: true, error: '', data: null });
    try {
      const data = await adminApi.getRequestDetail(reqId);
      setDetailModal({ open: true, loading: false, error: '', data });
    } catch (err) {
      setDetailModal({
        open: true,
        loading: false,
        error: err.response?.data?.detail || 'Failed to load submission files and details.',
        data: null,
      });
    }
  };

  const fetchQueue = async () => {
    setLoading(true);
    try {
      const params = {};
      if (statusFilter) params.status = statusFilter;
      if (trackFilter) params.service_type = trackFilter;
      if (search) params.search = search;
      const data = await adminApi.getRequests(params);
      setRequests(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load requests queue.');
    } finally {
      setLoading(false);
    }
  };

  const fetchPayments = async (silent = false) => {
    if (!silent) setPaymentsLoading(true);
    setPaymentsError('');
    try {
      const params = {};
      if (paymentStatusFilter) params.status = paymentStatusFilter;
      if (paymentSearch.trim()) params.search = paymentSearch.trim();
      if (paymentDateFrom) params.date_from = paymentDateFrom;
      if (paymentDateTo) params.date_to = paymentDateTo;
      const data = await adminApi.getPayments(params);
      setPayments(Array.isArray(data) ? data : []);
    } catch (err) {
      setPaymentsError(err.response?.data?.detail || err.message || 'Failed to load payment reconciliation queue.');
    } finally {
      if (!silent) setPaymentsLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab !== 'payments') return undefined;
    const intervalId = setInterval(() => {
      if (
        typeof document !== 'undefined' &&
        document.visibilityState === 'visible' &&
        !paymentVerifyModal.open &&
        !paymentRejectModal.open
      ) {
        fetchPayments(true);
      }
    }, 20000);
    return () => clearInterval(intervalId);
  }, [activeTab, paymentStatusFilter, paymentSearch, paymentDateFrom, paymentDateTo, paymentVerifyModal.open, paymentRejectModal.open]);

  const handleCopyUtr = async (paymentId, utrValue) => {
    try {
      await navigator.clipboard?.writeText(utrValue);
      setCopiedUtrId(paymentId);
      setTimeout(() => setCopiedUtrId(null), 1500);
    } catch {
      // Clipboard API unavailable
    }
  };

  const fetchAuditLogs = async () => {
    try {
      const data = await adminApi.getAuditLogs();
      setAuditLogs(data);
    } catch (err) {
      console.warn("Could not load audit logs:", err);
    }
  };

  const fetchSettings = async () => {
    try {
      const data = await adminApi.getSettings();
      setSettingsData(data);
    } catch (err) {
      console.warn("Could not load settings:", err);
    }
  };

  const fetchCustomers = async () => {
    setCustomersLoading(true);
    setCustomersError('');
    try {
      const params = customerSearch.trim() ? { search: customerSearch.trim() } : {};
      const data = await adminApi.getCustomers(params);
      setCustomers(data);
    } catch (err) {
      setCustomersError(err.response?.data?.detail || 'Failed to load customers.');
    } finally {
      setCustomersLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'queue') fetchQueue();
    if (activeTab === 'customers') fetchCustomers();
    if (activeTab === 'payments') fetchPayments();
    if (activeTab === 'audit') fetchAuditLogs();
    if (activeTab === 'settings') fetchSettings();
  }, [activeTab, statusFilter, trackFilter, paymentStatusFilter, paymentDateFrom, paymentDateTo]);

  const handleApprove = async (id) => {
    try {
      await adminApi.approveRequest(id);
      setSuccess(`Request #${id} approved successfully.`);
      fetchQueue();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to approve request.');
    }
  };

  const handleRejectSubmit = async (e) => {
    e.preventDefault();
    try {
      await adminApi.rejectRequest(rejectModal.reqId, rejectModal.reason);
      setSuccess(`Request rejected.`);
      setRejectModal({ open: false, reqId: null, reason: '' });
      fetchQueue();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reject request.');
    }
  };

  const handleQuoteSubmit = async (e) => {
    e.preventDefault();
    try {
      await adminApi.setQuote(quoteModal.reqId, parseInt(quoteModal.price, 10), quoteModal.deadline || null);
      setSuccess(`Quote of ₹${quoteModal.price} set` + (quoteModal.deadline ? ` with deadline ${quoteModal.deadline}.` : '.'));
      setQuoteModal({ open: false, reqId: null, price: '', deadline: '' });
      fetchQueue();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to set quote.');
    }
  };

  const handleMarkInProgress = async (id) => {
    try {
      await adminApi.markInProgress(id);
      setSuccess(`Request marked in progress.`);
      fetchQueue();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to transition to in_progress.');
    }
  };

  const handleDeliverablesSuccess = () => {
    setSuccess('Deliverables uploaded. Watermarked preview generated.');
    setDeliverablesModal({ open: false, reqId: null, pdfFile: null, docxFile: null });
    fetchQueue();
  };

  const handleVerifyPaymentSubmit = async (e) => {
    e.preventDefault();
    if (!paymentVerifyModal.bankConfirmed) {
      setError('Please confirm that you checked the actual bank statement before verifying.');
      return;
    }
    try {
      const received = parseInt(paymentVerifyModal.receivedAmount, 10);
      if (Number.isNaN(received) || received < 0) {
        setError('Please enter a valid received amount.');
        return;
      }
      const res = await adminApi.verifyPayment(paymentVerifyModal.paymentId, {
        actual_received_amount: received,
        bank_transaction_reference: paymentVerifyModal.bankRef.trim() || null,
        transaction_date: paymentVerifyModal.txDate || null,
        reconciliation_notes: paymentVerifyModal.reviewNote.trim() || null,
        bank_statement_confirmed: paymentVerifyModal.bankConfirmed,
      });
      if (res.status === 'verified' || res.status === 'overpayment') {
        setSuccess(`Verified ₹${res.received_amount || res.amount}! Deliverables unlocked for author.`);
      } else if (res.status === 'partially_paid') {
        setSuccess(`Partial payment recorded (₹${res.received_amount} of ₹${res.expected_amount}). Deliverables remain LOCKED.`);
      } else {
        setSuccess(`Payment rejected (₹${received} credited). Deliverables remain LOCKED.`);
      }
      setPaymentVerifyModal({
        open: false,
        paymentId: null,
        utr: '',
        expectedAmount: 0,
        claimedAmount: 0,
        priorReceived: 0,
        screenshotUrl: null,
        receivedAmount: '',
        bankRef: '',
        txDate: '',
        reviewNote: '',
        bankConfirmed: false,
      });
      fetchPayments();
      fetchQueue();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to verify payment.');
    }
  };

  const handleRejectPaymentSubmit = async (e) => {
    e.preventDefault();
    try {
      await adminApi.rejectPayment(paymentRejectModal.paymentId, paymentRejectModal.reason);
      setSuccess(`Payment rejected.`);
      setPaymentRejectModal({ open: false, paymentId: null, reason: '' });
      fetchPayments();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reject payment.');
    }
  };

  const handleSaveSettings = async (e) => {
    e.preventDefault();
    try {
      await adminApi.updateSettings({
        upi_id: settingsData.upi_id,
        ready_expiry_days: parseInt(settingsData.ready_expiry_days, 10),
      });
      setSuccess('Settings updated successfully.');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save settings.');
    }
  };

  const handleQrUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await adminApi.uploadQr(formData);
      setSettingsData({ ...settingsData, upi_qr_url: res.qr_url });
      setSuccess('QR Code image uploaded successfully.');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload QR image.');
    }
  };

  // Metrics
  const totalCount = requests.length;
  const pendingCount = requests.filter((r) => r.status === 'submitted').length;
  const needQuoteCount = requests.filter((r) => r.status === 'approved' && (!r.price || r.price === 0)).length;
  const inProgressCount = requests.filter((r) => r.status === 'in_progress').length;
  const paymentsPendingCount = requests.filter((r) => r.status === 'payment_submitted').length;
  const readyCount = requests.filter((r) => r.status === 'ready').length;

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center space-x-1.5 bg-purple-100 text-purple-800 text-xs font-bold px-3 py-1 rounded-full mb-2">
            <Shield className="w-3.5 h-3.5" />
            <span>Anonymous Editorial Management Portal</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
            Marginly Editorial Operations Center
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Review incoming research materials, quote custom tracks, reconcile UTR payments, and dispatch deliverables.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/dashboard"
            className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold bg-white hover:bg-slate-50 text-slate-700 rounded-lg border border-slate-300 shadow-sm transition"
          >
            <span>Switch to Author View</span>
            <ExternalLink className="w-3.5 h-3.5 text-slate-400" />
          </Link>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-500" />
            <span>{error}</span>
          </div>
          <button onClick={() => setError('')} className="text-red-500 font-bold ml-2">×</button>
        </div>
      )}

      {success && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-600" />
            <span>{success}</span>
          </div>
          <button onClick={() => setSuccess('')} className="text-emerald-700 font-bold ml-2">×</button>
        </div>
      )}

      {/* Metrics Row */}
      <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
        <div className="bg-white p-3.5 rounded-xl border border-slate-200 shadow-sm">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Total Queue</span>
          <p className="text-xl font-black text-slate-900 mt-0.5">{totalCount}</p>
        </div>
        <div className="bg-white p-3.5 rounded-xl border border-amber-200 bg-amber-50/20 shadow-sm">
          <span className="text-[10px] font-bold text-amber-700 uppercase tracking-wider">Needs Review</span>
          <p className="text-xl font-black text-amber-900 mt-0.5">{pendingCount}</p>
        </div>
        <div className="bg-white p-3.5 rounded-xl border border-purple-200 bg-purple-50/20 shadow-sm">
          <span className="text-[10px] font-bold text-purple-700 uppercase tracking-wider">Awaiting Quote</span>
          <p className="text-xl font-black text-purple-900 mt-0.5">{needQuoteCount}</p>
        </div>
        <div className="bg-white p-3.5 rounded-xl border border-cyan-200 bg-cyan-50/20 shadow-sm">
          <span className="text-[10px] font-bold text-cyan-700 uppercase tracking-wider">In Progress</span>
          <p className="text-xl font-black text-cyan-900 mt-0.5">{inProgressCount}</p>
        </div>
        <div className="bg-white p-3.5 rounded-xl border border-orange-200 bg-orange-50/20 shadow-sm">
          <span className="text-[10px] font-bold text-orange-700 uppercase tracking-wider">UTR Pending</span>
          <p className="text-xl font-black text-orange-900 mt-0.5">{paymentsPendingCount}</p>
        </div>
        <div className="bg-white p-3.5 rounded-xl border border-indigo-200 bg-indigo-50/20 shadow-sm">
          <span className="text-[10px] font-bold text-indigo-700 uppercase tracking-wider">Awaiting Payment</span>
          <p className="text-xl font-black text-indigo-900 mt-0.5">{readyCount}</p>
        </div>
      </div>

      {/* Admin Navigation Tabs */}
      <div className="flex border-b border-slate-200 space-x-4">
        {[
          { key: 'queue', label: 'Manuscript Queue', icon: List },
          { key: 'customers', label: 'Customers', icon: Users },
          { key: 'payments', label: 'UTR Payment Reconciliation', icon: CreditCard },
          { key: 'audit', label: 'Audit Trail', icon: Shield },
          { key: 'settings', label: 'System Settings', icon: Settings },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center space-x-2 py-3 px-1 border-b-2 text-xs font-bold transition ${
                activeTab === tab.key
                  ? 'border-purple-600 text-purple-700'
                  : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: MANUSCRIPT QUEUE */}
      {activeTab === 'queue' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-3 items-center justify-between">
            <div className="relative flex-1 w-full md:w-auto">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchQueue()}
                placeholder="Search order ref, title, discipline..."
                className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg pl-9 pr-4 py-2 focus:outline-none focus:ring-1 focus:ring-purple-500"
              />
            </div>
            <div className="flex flex-wrap gap-2 w-full md:w-auto">
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 font-medium"
              >
                <option value="">All Statuses</option>
                <option value="submitted">Submitted (Needs Action)</option>
                <option value="approved">Approved</option>
                <option value="quoted">Quoted</option>
                <option value="in_progress">In Progress</option>
                <option value="ready">Ready (Payment Required)</option>
                <option value="payment_submitted">UTR Submitted</option>
                <option value="paid">Paid</option>
                <option value="rejected">Rejected</option>
              </select>
              <select
                value={trackFilter}
                onChange={(e) => setTrackFilter(e.target.value)}
                className="text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 font-medium"
              >
                <option value="">All Tracks</option>
                <option value="article">Article (₹1000)</option>
                <option value="journal_paper">Journal Paper (₹3000)</option>
                <option value="thesis">Thesis</option>
                <option value="project">Project</option>
              </select>
              <button
                onClick={fetchQueue}
                className="px-3 py-2 bg-purple-50 text-purple-700 hover:bg-purple-100 rounded-lg text-xs font-semibold flex items-center space-x-1"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Filter</span>
              </button>
            </div>
          </div>

          {/* Table */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-600">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[10px]">
                  <tr>
                    <th className="px-4 py-3">Order Ref</th>
                    <th className="px-4 py-3">Manuscript Title</th>
                    <th className="px-4 py-3">Track</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Fee</th>
                    <th className="px-4 py-3">Submitted</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {requests.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-12 text-center text-slate-400">
                        No manuscript requests found matching filters.
                      </td>
                    </tr>
                  ) : (
                    requests.map((r) => (
                      <tr key={r.id} className="hover:bg-slate-50 transition">
                        <td className="px-4 py-3 font-mono font-bold text-slate-900">{r.order_ref}</td>
                        <td className="px-4 py-3 max-w-xs truncate font-semibold text-slate-800">
                          <Link to={`/requests/${r.id}`} className="hover:text-purple-700">{r.title}</Link>
                        </td>
                        <td className="px-4 py-3 capitalize">{r.service_type.replace('_', ' ')}</td>
                        <td className="px-4 py-3">
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-100 text-slate-700">
                            {r.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-bold text-slate-900">{r.price ? `₹${r.price}` : 'Quote Required'}</td>
                        <td className="px-4 py-3 text-slate-400">{new Date(r.created_at).toLocaleDateString()}</td>
                        <td className="px-4 py-3 text-right space-x-1 whitespace-nowrap">
                          {r.status === 'submitted' && (
                            <>
                              <button
                                onClick={() => handleApprove(r.id)}
                                className="px-2 py-1 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 rounded text-[11px] font-bold"
                              >
                                Approve
                              </button>
                              <button
                                onClick={() => setRejectModal({ open: true, reqId: r.id, reason: '' })}
                                className="px-2 py-1 bg-red-50 text-red-700 hover:bg-red-100 rounded text-[11px] font-bold"
                              >
                                Reject
                              </button>
                            </>
                          )}
                          {r.status === 'approved' && (!r.price || r.price === 0) && (
                            <button
                              onClick={() => setQuoteModal({ open: true, reqId: r.id, price: '', deadline: '' })}
                              className="px-2 py-1 bg-purple-50 text-purple-700 hover:bg-purple-100 rounded text-[11px] font-bold"
                            >
                              Set Quote
                            </button>
                          )}
                          {r.status === 'quoted' && (
                            <button
                              onClick={() => handleMarkInProgress(r.id)}
                              className="px-2 py-1 bg-cyan-50 text-cyan-700 hover:bg-cyan-100 rounded text-[11px] font-bold"
                            >
                              Start Editing
                            </button>
                          )}
                          {['in_progress', 'ready'].includes(r.status) && (
                            <button
                              onClick={() => setDeliverablesModal({ open: true, reqId: r.id, pdfFile: null, docxFile: null })}
                              className="px-2 py-1 bg-brand-50 text-brand-700 hover:bg-brand-100 rounded text-[11px] font-bold inline-flex items-center space-x-1"
                            >
                              <Upload className="w-3 h-3" />
                              <span>Upload Final</span>
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => handleOpenDetailModal(r.id)}
                            className="px-2 py-1 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 rounded text-[11px] font-bold inline-flex items-center space-x-1"
                          >
                            <Eye className="w-3 h-3" />
                            <span>Files &amp; Data</span>
                          </button>
                          <Link
                            to={`/admin/customers/${r.user_id}/requests/${r.id}`}
                            className="px-2 py-1 bg-purple-700 hover:bg-purple-800 text-white rounded text-[11px] font-bold inline-block"
                          >
                            Workspace
                          </Link>
                          <Link
                            to={`/requests/${r.id}`}
                            className="px-2 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded text-[11px] font-bold inline-block"
                          >
                            Details
                          </Link>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 1B: CUSTOMERS CRM */}
      {activeTab === 'customers' && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <div className="p-4 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">Customer Directory</h3>
              <p className="text-xs text-slate-500">Select a customer to view their profile and open individual manuscript workspaces.</p>
            </div>
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={customerSearch}
                onChange={(e) => setCustomerSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchCustomers()}
                placeholder="Search customer name or email..."
                className="px-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg"
              />
              <button
                type="button"
                onClick={fetchCustomers}
                className="px-3 py-1.5 text-xs font-semibold bg-purple-700 text-white rounded-lg hover:bg-purple-800"
              >
                Search
              </button>
            </div>
          </div>
          {customersError && (
            <div role="alert" className="m-4 p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-800">
              {customersError}
            </div>
          )}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-600">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="px-4 py-3">Customer ID</th>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Requests</th>
                  <th className="px-4 py-3">Joined</th>
                  <th className="px-4 py-3 text-right">Profile</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {customersLoading ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-slate-400">Loading customers...</td>
                  </tr>
                ) : customers.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-8 text-center text-slate-400">No customers found.</td>
                  </tr>
                ) : (
                  customers.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono font-bold text-slate-900">#{c.id}</td>
                      <td className="px-4 py-3 font-semibold text-slate-900">{c.name}</td>
                      <td className="px-4 py-3">{c.email}</td>
                      <td className="px-4 py-3 font-bold">{c.request_count}</td>
                      <td className="px-4 py-3 text-slate-400">{new Date(c.created_at).toLocaleDateString()}</td>
                      <td className="px-4 py-3 text-right">
                        <Link
                          to={`/admin/customers/${c.id}`}
                          className="px-3 py-1 bg-purple-700 hover:bg-purple-800 text-white rounded text-[11px] font-bold inline-block"
                        >
                          Customer Profile
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: UTR PAYMENT RECONCILIATION */}
      {activeTab === 'payments' && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <div className="p-4 border-b border-slate-100 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-bold text-slate-900">Manual UPI Payment Reconciliations</h3>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-orange-100 text-orange-800">
                  {payments.filter((p) => p.status === 'submitted' || p.status === 'under_verification').length} Pending
                </span>
              </div>
              <p className="text-xs text-slate-500">Reconcile 12-digit UTR references against bank receipts (auto-refreshes every 20s).</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
                <input
                  type="text"
                  value={paymentSearch}
                  onChange={(e) => setPaymentSearch(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && fetchPayments()}
                  placeholder="UTR, Order Ref, Email..."
                  className="pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>
              <select
                value={paymentStatusFilter}
                onChange={(e) => setPaymentStatusFilter(e.target.value)}
                aria-label="Filter payment status"
                className="text-xs bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5"
              >
                <option value="">All Statuses</option>
                <option value="submitted">Submitted</option>
                <option value="partially_paid">Partially Paid</option>
                <option value="verified">Verified</option>
                <option value="overpayment">Overpayment</option>
                <option value="rejected">Rejected</option>
              </select>
              <input
                type="date"
                value={paymentDateFrom}
                onChange={(e) => setPaymentDateFrom(e.target.value)}
                aria-label="From date"
                className="text-xs bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5"
              />
              <input
                type="date"
                value={paymentDateTo}
                onChange={(e) => setPaymentDateTo(e.target.value)}
                aria-label="To date"
                className="text-xs bg-slate-50 border border-slate-200 rounded-lg px-2 py-1.5"
              />
              <button
                type="button"
                onClick={() => fetchPayments()}
                className="px-2.5 py-1.5 text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg inline-flex items-center gap-1"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${paymentsLoading ? 'animate-spin' : ''}`} />
                <span>Refresh</span>
              </button>
            </div>
          </div>

          {paymentsError && (
            <div role="alert" className="m-4 p-3 bg-red-50 border border-red-200 rounded-xl flex items-center justify-between text-xs text-red-800">
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{paymentsError}</span>
              </div>
              <button
                type="button"
                onClick={() => fetchPayments()}
                className="px-3 py-1 bg-red-600 text-white rounded-lg font-semibold hover:bg-red-700"
              >
                Retry
              </button>
            </div>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-600">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="px-4 py-3">Payment / Request</th>
                  <th className="px-4 py-3">Customer</th>
                  <th className="px-4 py-3">12-Digit UTR</th>
                  <th className="px-4 py-3">Expected / Claimed / Received</th>
                  <th className="px-4 py-3">Screenshot</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Submitted</th>
                  <th className="px-4 py-3 text-right">Decision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {paymentsLoading && payments.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="px-4 py-12 text-center text-slate-400">
                      <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2" />
                      Loading payment queue...
                    </td>
                  </tr>
                ) : !paymentsError && payments.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="px-4 py-12 text-center text-slate-400">
                      No payment submissions match the current filter.
                    </td>
                  </tr>
                ) : (
                  payments.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3">
                        <div className="font-mono font-bold text-slate-900">#{p.id}</div>
                        <Link to={`/requests/${p.request_id}`} className="text-purple-700 font-bold hover:underline">
                          {p.order_ref || `Req #${p.request_id}`}
                        </Link>
                      </td>
                      <td className="px-4 py-3">
                        <div className="font-semibold text-slate-900">{p.customer_name || 'Customer'}</div>
                        <div className="text-[11px] text-slate-500">{p.customer_email || '—'}</div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="inline-flex items-center gap-1.5 font-mono font-bold text-slate-900">
                          <span>{p.utr}</span>
                          <button
                            type="button"
                            onClick={() => handleCopyUtr(p.id, p.utr)}
                            title="Copy UTR"
                            className="p-1 rounded hover:bg-slate-200 text-slate-500"
                          >
                            {copiedUtrId === p.id ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                          </button>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="text-[11px] text-slate-500">Expected: <strong className="text-slate-900">₹{p.expected_amount ?? p.amount}</strong></div>
                        <div className="text-[11px] text-slate-500">Claimed: <strong className="text-slate-900">₹{p.amount}</strong></div>
                        <div className="text-[11px] text-emerald-700 font-semibold">Verified: ₹{p.received_amount ?? 0}</div>
                      </td>
                      <td className="px-4 py-3">
                        {p.screenshot_url ? (
                          <a
                            href={resolveApiUrl(p.screenshot_url)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center space-x-1 text-purple-700 font-semibold hover:underline"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            <span>Proof</span>
                          </a>
                        ) : (
                          <span className="text-slate-400">No file</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                          p.status === 'verified' || p.status === 'overpayment' ? 'bg-emerald-100 text-emerald-800' :
                          p.status === 'partially_paid' ? 'bg-amber-100 text-amber-800' :
                          p.status === 'rejected' ? 'bg-red-100 text-red-800' : 'bg-orange-100 text-orange-800'
                        }`}>
                          {p.status.replace('_', ' ')}
                        </span>
                        {(p.reconciliation_notes || p.rejection_reason) && (
                          <p className="text-[11px] text-slate-500 mt-1 max-w-xs">{p.reconciliation_notes || p.rejection_reason}</p>
                        )}
                      </td>
                      <td className="px-4 py-3 text-slate-400">{new Date(p.created_at).toLocaleDateString()}</td>
                      <td className="px-4 py-3 text-right space-x-1 whitespace-nowrap">
                        {(p.status === 'submitted' || p.status === 'under_verification') && (
                          <>
                            <button
                              onClick={() =>
                                setPaymentVerifyModal({
                                  open: true,
                                  paymentId: p.id,
                                  utr: p.utr,
                                  expectedAmount: p.expected_amount || p.amount,
                                  claimedAmount: p.amount,
                                  priorReceived: p.received_amount || 0,
                                  screenshotUrl: p.screenshot_url,
                                  receivedAmount: String(p.amount),
                                  bankRef: '',
                                  txDate: new Date().toISOString().slice(0, 10),
                                  reviewNote: '',
                                  bankConfirmed: false,
                                })
                              }
                              className="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded text-[11px] font-bold"
                            >
                              Verify / Reconcile
                            </button>
                            <button
                              onClick={() => setPaymentRejectModal({ open: true, paymentId: p.id, reason: '' })}
                              className="px-2.5 py-1 bg-red-50 text-red-700 hover:bg-red-100 rounded text-[11px] font-bold"
                            >
                              Reject
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: AUDIT TRAIL */}
      {activeTab === 'audit' && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-sm">
          <div className="p-4 border-b border-slate-100">
            <h3 className="text-sm font-bold text-slate-900">Immutable Audit Trail</h3>
            <p className="text-xs text-slate-500">Every administrative action, state transition, and payment reconciliation is logged here.</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-600">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Request ID</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
                {auditLogs.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="px-4 py-12 text-center text-slate-400">No audit records found.</td>
                  </tr>
                ) : (
                  auditLogs.map((log) => (
                    <tr key={log.id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 text-slate-500">{new Date(log.created_at).toLocaleString()}</td>
                      <td className="px-4 py-2.5 font-bold text-purple-700">{log.action}</td>
                      <td className="px-4 py-2.5">{log.request_id ? `#${log.request_id}` : '-'}</td>
                      <td className="px-4 py-2.5 text-slate-800">{log.details}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: SYSTEM SETTINGS */}
      {activeTab === 'settings' && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 sm:p-8 max-w-2xl shadow-sm space-y-6">
          <div>
            <h3 className="text-base font-bold text-slate-900">Payment & Operational Settings</h3>
            <p className="text-xs text-slate-500">Configure your manual UPI recipient details and expiry limits.</p>
          </div>

          <form onSubmit={handleSaveSettings} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Merchant / Receiving UPI ID *
              </label>
              <input
                type="text"
                value={settingsData.upi_id}
                onChange={(e) => setSettingsData({ ...settingsData, upi_id: e.target.value })}
                className="w-full text-xs font-mono bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Unpaid Ready Request Expiry Window (Days) *
              </label>
              <input
                type="number"
                value={settingsData.ready_expiry_days}
                onChange={(e) => setSettingsData({ ...settingsData, ready_expiry_days: e.target.value })}
                className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <p className="text-[10px] text-slate-400 mt-1">Default is 7 days before an unpaid ready quote expires.</p>
            </div>

            <button
              type="submit"
              className="px-4 py-2 bg-purple-700 hover:bg-purple-800 text-white font-bold text-xs rounded-lg shadow-sm transition"
            >
              Save Settings
            </button>
          </form>

          <div className="pt-4 border-t border-slate-100 space-y-3">
            <h4 className="text-xs font-bold uppercase text-slate-600 tracking-wider">Replace Payment QR Code Image</h4>
            <div className="flex items-center space-x-4">
              <img src={resolveApiUrl(settingsData.upi_qr_url)} alt="Current QR" className="w-24 h-24 rounded border p-1 object-contain" />
              <div>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleQrUpload}
                  className="text-xs text-slate-500 file:mr-2 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-purple-50 file:text-purple-700 hover:file:bg-purple-100"
                />
                <p className="text-[10px] text-slate-400 mt-1">Upload a clear square PNG or JPG of your UPI QR code.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 1: SET QUOTE & DEADLINE */}
      {quoteModal.open && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Set Custom Quote & Deadline</h3>
            <form onSubmit={handleQuoteSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Price (INR) *</label>
                <input
                  type="number"
                  required
                  value={quoteModal.price}
                  onChange={(e) => setQuoteModal({ ...quoteModal, price: e.target.value })}
                  placeholder="Enter price in INR (e.g. 4500)"
                  className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Delivery Deadline *</label>
                <input
                  type="date"
                  required
                  value={quoteModal.deadline}
                  onChange={(e) => setQuoteModal({ ...quoteModal, deadline: e.target.value })}
                  className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setQuoteModal({ open: false, reqId: null, price: '', deadline: '' })}
                  className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 text-xs font-bold bg-purple-700 text-white rounded-lg hover:bg-purple-800"
                >
                  Confirm Quote
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 2: REJECT REQUEST */}
      {rejectModal.open && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl p-6 max-w-md w-full space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Reject Manuscript Submission</h3>
            <form onSubmit={handleRejectSubmit} className="space-y-4">
              <textarea
                required
                rows={3}
                value={rejectModal.reason}
                onChange={(e) => setRejectModal({ ...rejectModal, reason: e.target.value })}
                placeholder="Provide constructive reason for the researcher..."
                className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-red-500"
              />
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setRejectModal({ open: false, reqId: null, reason: '' })}
                  className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 text-xs font-bold bg-red-600 text-white rounded-lg hover:bg-red-700"
                >
                  Confirm Rejection
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 3: UPLOAD FINAL DELIVERABLES */}
      <DeliverablesUploadModal
        open={deliverablesModal.open}
        reqId={deliverablesModal.reqId}
        onClose={() => setDeliverablesModal({ open: false, reqId: null, pdfFile: null, docxFile: null })}
        onSuccess={handleDeliverablesSuccess}
      />

      {/* MODAL 4: REJECT PAYMENT */}
      {paymentRejectModal.open && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full space-y-4 shadow-xl">
            <h3 className="text-base font-bold text-slate-900">Reject UTR Payment</h3>
            <form onSubmit={handleRejectPaymentSubmit} className="space-y-4">
              <textarea
                required
                rows={3}
                value={paymentRejectModal.reason}
                onChange={(e) => setPaymentRejectModal({ ...paymentRejectModal, reason: e.target.value })}
                placeholder="Reason (e.g. UTR not found on statement or amount mismatch)..."
                className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-red-500"
              />
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setPaymentRejectModal({ open: false, paymentId: null, reason: '' })}
                  className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 text-xs font-bold bg-red-600 text-white rounded-lg hover:bg-red-700"
                >
                  Confirm Reject
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 5: VERIFY / REVIEW PAYMENT AMOUNT */}
      {paymentVerifyModal.open && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl p-6 max-w-lg w-full space-y-4 shadow-xl">
            <div>
              <h3 className="text-base font-bold text-slate-900">Reconcile &amp; Verify Bank Payment</h3>
              <div className="mt-2 grid grid-cols-3 gap-2 bg-slate-50 p-3 rounded-xl border border-slate-200 text-xs">
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Expected Fee</span>
                  <strong className="text-slate-900">₹{paymentVerifyModal.expectedAmount}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Claimed UTR</span>
                  <strong className="text-slate-900">₹{paymentVerifyModal.claimedAmount}</strong>
                </div>
                <div>
                  <span className="text-slate-500 block text-[10px] uppercase">Previously Verified</span>
                  <strong className="text-emerald-700">₹{paymentVerifyModal.priorReceived}</strong>
                </div>
              </div>
              <div className="mt-2 flex items-center justify-between text-xs text-slate-600">
                <span>UTR: <strong className="font-mono text-slate-900">{paymentVerifyModal.utr}</strong></span>
                {paymentVerifyModal.screenshotUrl && (
                  <a
                    href={resolveApiUrl(paymentVerifyModal.screenshotUrl)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-purple-700 font-semibold hover:underline"
                  >
                    View Screenshot
                  </a>
                )}
              </div>
            </div>
            <form onSubmit={handleVerifyPaymentSubmit} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                  Actual Credited Amount in Bank (₹) *
                </label>
                <input
                  type="number"
                  min="0"
                  required
                  value={paymentVerifyModal.receivedAmount}
                  onChange={(e) => setPaymentVerifyModal({ ...paymentVerifyModal, receivedAmount: e.target.value })}
                  className="w-full text-sm font-mono bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
                {(paymentVerifyModal.priorReceived + Number(paymentVerifyModal.receivedAmount || 0)) < Number(paymentVerifyModal.expectedAmount) && (
                  <p className="text-[11px] text-amber-700 font-semibold mt-1">
                    Remaining balance after this credit: ₹{Number(paymentVerifyModal.expectedAmount) - (paymentVerifyModal.priorReceived + Number(paymentVerifyModal.receivedAmount || 0))}. Deliverables stay LOCKED.
                  </p>
                )}
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                    Bank Reference
                  </label>
                  <input
                    type="text"
                    value={paymentVerifyModal.bankRef}
                    onChange={(e) => setPaymentVerifyModal({ ...paymentVerifyModal, bankRef: e.target.value })}
                    placeholder="e.g. HDFC/IMPS/..."
                    className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                    Transaction Date
                  </label>
                  <input
                    type="date"
                    value={paymentVerifyModal.txDate}
                    onChange={(e) => setPaymentVerifyModal({ ...paymentVerifyModal, txDate: e.target.value })}
                    className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                  Reconciliation Notes
                </label>
                <textarea
                  rows={2}
                  value={paymentVerifyModal.reviewNote}
                  onChange={(e) => setPaymentVerifyModal({ ...paymentVerifyModal, reviewNote: e.target.value })}
                  placeholder="Optional remark shown to the customer if partial/rejected..."
                  className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <label className="flex items-start gap-2 text-xs text-slate-700 bg-slate-50 p-2.5 rounded-lg border border-slate-200 cursor-pointer">
                <input
                  type="checkbox"
                  checked={paymentVerifyModal.bankConfirmed}
                  onChange={(e) => setPaymentVerifyModal({ ...paymentVerifyModal, bankConfirmed: e.target.checked })}
                  className="mt-0.5 rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                />
                <span>I confirm I have verified this credit in the actual bank statement / UPI merchant settlement.</span>
              </label>
              <div className="flex justify-end space-x-2 pt-1">
                <button
                  type="button"
                  onClick={() =>
                    setPaymentVerifyModal({
                      open: false,
                      paymentId: null,
                      utr: '',
                      expectedAmount: 0,
                      claimedAmount: 0,
                      priorReceived: 0,
                      screenshotUrl: null,
                      receivedAmount: '',
                      bankRef: '',
                      txDate: '',
                      reviewNote: '',
                      bankConfirmed: false,
                    })
                  }
                  className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!paymentVerifyModal.bankConfirmed}
                  className="px-4 py-1.5 text-xs font-bold bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 disabled:opacity-50"
                >
                  {(paymentVerifyModal.priorReceived + Number(paymentVerifyModal.receivedAmount || 0)) >= Number(paymentVerifyModal.expectedAmount)
                    ? 'Verify & Unlock Deliverables'
                    : 'Record Partial / Shortfall (Keep Locked)'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {/* MODAL 6: SUBMISSION DATA & CUSTOMER FILES */}
      {detailModal.open && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl p-6 max-w-2xl w-full max-h-[85vh] overflow-y-auto space-y-5 shadow-xl border border-slate-200">
            <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  {detailModal.data ? `${detailModal.data.request.order_ref} — ${detailModal.data.request.title}` : 'Submission Files & Data'}
                </h3>
                {detailModal.data?.author && (
                  <p className="text-xs text-slate-500 mt-0.5">
                    Author: <strong className="text-slate-800">{detailModal.data.author.name}</strong> ({detailModal.data.author.email})
                  </p>
                )}
              </div>
              <button
                type="button"
                aria-label="Close details modal"
                onClick={() => setDetailModal({ open: false, loading: false, error: '', data: null })}
                className="p-1 text-slate-400 hover:text-slate-700 rounded"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {detailModal.loading ? (
              <div className="py-10 flex items-center justify-center gap-2 text-xs text-slate-500">
                <Loader2 className="w-4 h-4 animate-spin text-brand-600" />
                <span>Loading submission files &amp; metadata...</span>
              </div>
            ) : detailModal.error ? (
              <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700">
                {detailModal.error}
              </div>
            ) : detailModal.data && (
              <>
                {/* Uploaded Files */}
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                      Uploaded Files ({detailModal.data.files?.length || 0})
                    </h4>
                    <button
                      type="button"
                      onClick={() => handleOpenDetailModal(detailModal.data.request.id)}
                      className="text-[11px] font-semibold text-brand-600 hover:underline inline-flex items-center gap-1"
                    >
                      <RefreshCw className="w-3 h-3" />
                      <span>Refresh Links</span>
                    </button>
                  </div>

                  {!detailModal.data.files || detailModal.data.files.length === 0 ? (
                    <p className="text-xs text-slate-400 border border-dashed border-slate-200 rounded-xl p-4 text-center">
                      No files uploaded for this submission yet.
                    </p>
                  ) : (
                    <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
                      {detailModal.data.files.map((f) => (
                        <div key={f.id} className="px-4 py-3 flex items-center justify-between gap-3 bg-white">
                          <div className="min-w-0">
                            <p className="text-xs font-semibold text-slate-900 truncate">{f.filename}</p>
                            <p className="text-[11px] text-slate-500">
                              <span className="uppercase font-semibold text-indigo-700">{f.file_kind.replace(/_/g, ' ')}</span>
                              {' • '}
                              {f.size_bytes ? `${(f.size_bytes / 1024).toFixed(1)} KB` : 'Size unknown'}
                            </p>
                          </div>
                          <a
                            href={resolveApiUrl(f.download_url)}
                            download={f.filename}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold flex-shrink-0 transition"
                          >
                            <Download className="w-3.5 h-3.5" />
                            <span>Download</span>
                          </a>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Submission Metadata & Notes */}
                <div className="space-y-2">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">Submission Metadata &amp; Notes</h4>
                  {detailModal.data.request.notes && (
                    <p className="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-xl p-3">
                      <strong>Author Notes:</strong> {detailModal.data.request.notes}
                    </p>
                  )}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 bg-slate-50 border border-slate-200 rounded-xl p-3 text-xs">
                    {Object.entries(detailModal.data.request.metadata_json || {}).map(([k, v]) => (
                      <div key={k} className="truncate">
                        <span className="text-slate-500 capitalize">{k.replace(/_/g, ' ')}: </span>
                        <strong className="text-slate-800">{String(v)}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

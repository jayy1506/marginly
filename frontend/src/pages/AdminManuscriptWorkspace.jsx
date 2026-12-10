import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { adminApi } from '../api/admin';
import { requestsApi } from '../api/requests';
import { resolveApiUrl } from '../api/client';
import { DeliverablesUploadModal } from '../components/DeliverablesUploadModal';
import { PdfPreviewModal } from '../components/PdfPreviewModal';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  CreditCard,
  Download,
  Eye,
  FileText,
  FolderOpen,
  History,
  Layers,
  Loader2,
  MessageSquare,
  RefreshCw,
  Save,
  Send,
  Shield,
  Upload,
} from 'lucide-react';

const WORKSPACE_TABS = [
  { key: 'overview', label: 'Overview', icon: Layers },
  { key: 'original', label: 'Original Submission', icon: Shield },
  { key: 'documents', label: 'Uploaded Documents', icon: FolderOpen },
  { key: 'requirements', label: 'Research Requirements', icon: FileText },
  { key: 'editorial', label: 'Editorial Workspace', icon: CheckCircle2 },
  { key: 'deliverables', label: 'Deliverables', icon: Upload },
  { key: 'payments', label: 'Payments', icon: CreditCard },
  { key: 'messages', label: 'Messages', icon: MessageSquare },
  { key: 'revisions', label: 'Revisions', icon: RefreshCw },
  { key: 'timeline', label: 'Activity Timeline', icon: History },
];

const CATEGORY_LABELS = {
  original_manuscripts: 'Original Manuscripts',
  research_datasets: 'Research Datasets',
  reference_documents: 'Reference Documents',
  journal_guidelines: 'Journal Guidelines',
  tables_and_figures: 'Tables & Figures',
  supporting_materials: 'Supporting Materials',
  editorial_working_files: 'Editorial Working Files',
  final_deliverables: 'Final Deliverables',
  revised_deliverables: 'Revised Deliverables',
};

const renderValue = (val) => {
  if (val === null || val === undefined || val === '') {
    return <span className="text-slate-400 italic">Not Provided</span>;
  }
  return <span className="text-slate-900 whitespace-pre-wrap">{String(val)}</span>;
};

export const AdminManuscriptWorkspace = () => {
  const { customerId, requestId } = useParams();
  const [activeTab, setActiveTab] = useState('overview');
  const [workspace, setWorkspace] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Lazy-loaded tab payloads
  const [tabLoading, setTabLoading] = useState(false);
  const [docsData, setDocsData] = useState(null);
  const [paymentsData, setPaymentsData] = useState(null);
  const [messagesData, setMessagesData] = useState(null);
  const [revisionsData, setRevisionsData] = useState(null);
  const [timelineData, setTimelineData] = useState(null);

  // Editorial workspace form
  const [editorialForm, setEditorialForm] = useState({
    internal_notes: '',
    review_observations: '',
    progress_percent: 0,
    deadline: '',
    status: 'submitted',
    editorial_checklist: [],
  });
  const [newCheckItem, setNewCheckItem] = useState('');
  const [savingEditorial, setSavingEditorial] = useState(false);

  // Message & revision forms
  const [replyText, setReplyText] = useState('');
  const [revInstructions, setRevInstructions] = useState('');
  const [uploadOpen, setUploadOpen] = useState(false);
  const [docSearch, setDocSearch] = useState('');
  const [docCategoryFilter, setDocCategoryFilter] = useState('');
  const [zipDownloading, setZipDownloading] = useState(false);
  const [pdfModal, setPdfModal] = useState({ open: false, title: '', viewUrl: '', downloadUrl: '' });

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await adminApi.getWorkspace(customerId, requestId);
      setWorkspace(res);
      setEditorialForm({
        internal_notes: res.editorial?.internal_notes || '',
        review_observations: res.editorial?.review_observations || '',
        progress_percent: res.editorial?.progress_percent || 0,
        deadline: res.editorial?.deadline || '',
        status: res.editorial?.status || res.overview.status,
        editorial_checklist: res.editorial?.editorial_checklist || [],
      });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load manuscript workspace.');
    } finally {
      setLoading(false);
    }
  }, [customerId, requestId]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const loadTab = useCallback(
    async (tabKey, force = false) => {
      if (tabKey === 'documents' || tabKey === 'deliverables') {
        if (!force && docsData) return;
        setTabLoading(true);
        try {
          setDocsData(await adminApi.getWorkspaceDocuments(customerId, requestId));
        } finally {
          setTabLoading(false);
        }
      } else if (tabKey === 'payments') {
        if (!force && paymentsData) return;
        setTabLoading(true);
        try {
          setPaymentsData(await adminApi.getWorkspacePayments(customerId, requestId));
        } finally {
          setTabLoading(false);
        }
      } else if (tabKey === 'messages') {
        if (!force && messagesData) return;
        setTabLoading(true);
        try {
          setMessagesData(await adminApi.getWorkspaceMessages(customerId, requestId));
        } finally {
          setTabLoading(false);
        }
      } else if (tabKey === 'revisions') {
        if (!force && revisionsData) return;
        setTabLoading(true);
        try {
          setRevisionsData(await adminApi.getWorkspaceRevisions(customerId, requestId));
        } finally {
          setTabLoading(false);
        }
      } else if (tabKey === 'timeline') {
        if (!force && timelineData) return;
        setTabLoading(true);
        try {
          setTimelineData(await adminApi.getWorkspaceTimeline(customerId, requestId));
        } finally {
          setTabLoading(false);
        }
      }
    },
    [customerId, requestId, docsData, paymentsData, messagesData, revisionsData, timelineData]
  );

  useEffect(() => {
    loadTab(activeTab);
  }, [activeTab, loadTab]);

  const handleSaveEditorial = async (e) => {
    e.preventDefault();
    setSavingEditorial(true);
    setError('');
    setSuccess('');
    try {
      await adminApi.updateWorkspaceEditorial(customerId, requestId, {
        internal_notes: editorialForm.internal_notes,
        review_observations: editorialForm.review_observations,
        progress_percent: Number(editorialForm.progress_percent),
        deadline: editorialForm.deadline,
        status: editorialForm.status,
        editorial_checklist: editorialForm.editorial_checklist,
      });
      setSuccess('Editorial workspace saved.');
      await loadWorkspace();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save editorial workspace.');
    } finally {
      setSavingEditorial(false);
    }
  };

  const handleAddCheckItem = () => {
    if (!newCheckItem.trim()) return;
    setEditorialForm((prev) => ({
      ...prev,
      editorial_checklist: [...prev.editorial_checklist, { label: newCheckItem.trim(), done: false }],
    }));
    setNewCheckItem('');
  };

  const handleSendReply = async (e) => {
    e.preventDefault();
    if (!replyText.trim()) return;
    try {
      await requestsApi.postComment(requestId, replyText.trim());
      setReplyText('');
      await loadTab('messages', true);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to send message.');
    }
  };

  const handleCreateRevision = async (e) => {
    e.preventDefault();
    if (!revInstructions.trim()) return;
    try {
      await adminApi.createWorkspaceRevision(customerId, requestId, revInstructions.trim());
      setRevInstructions('');
      await loadTab('revisions', true);
      await loadTab('timeline', true);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create revision.');
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 text-center text-slate-500 text-sm">
        <Loader2 className="w-6 h-6 animate-spin mx-auto mb-2 text-purple-600" />
        Loading individual manuscript workspace...
      </div>
    );
  }

  if (error && !workspace) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 space-y-4">
        <Link to={`/admin/customers/${customerId}`} className="text-xs font-semibold text-purple-700 hover:underline">
          ← Back to Customer Profile
        </Link>
        <div role="alert" className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-800">
          {error}
        </div>
      </div>
    );
  }

  const { customer, overview, original_submission: orig, service_fields: serviceFields } = workspace;

  return (
    <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 space-y-6">
      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
        <Link to="/admin" className="hover:text-purple-700 font-semibold">Admin Dashboard</Link>
        <span>/</span>
        <Link to="/admin" className="hover:text-purple-700">Customers</Link>
        <span>/</span>
        <Link to={`/admin/customers/${customer.id}`} className="hover:text-purple-700 font-semibold">{customer.name}</Link>
        <span>/</span>
        <span className="text-slate-900 font-bold">Workspace #{overview.id} ({overview.order_ref})</span>
      </nav>

      {error && (
        <div role="alert" className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-800 flex items-center justify-between">
          <span>{error}</span>
          <button type="button" onClick={() => setError('')} className="font-bold">×</button>
        </div>
      )}
      {success && (
        <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center justify-between">
          <span>{success}</span>
          <button type="button" onClick={() => setSuccess('')} className="font-bold">×</button>
        </div>
      )}

      {/* Workspace Header Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase bg-purple-100 text-purple-800">
                {overview.service_type.replace('_', ' ')}
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-100 text-slate-800">
                Editorial: {overview.status.replace('_', ' ')}
              </span>
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase bg-emerald-100 text-emerald-800">
                Payment: {overview.payment_status.replace('_', ' ')}
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900">{overview.title}</h1>
            <p className="text-xs text-slate-500">
              Request ID: <strong className="font-mono text-slate-800">#{overview.id}</strong> • Order Ref:{' '}
              <strong className="font-mono text-slate-800">{overview.order_ref}</strong> • Customer:{' '}
              <strong className="text-slate-800">{customer.name}</strong> ({customer.username} / {customer.email})
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setUploadOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-purple-700 hover:bg-purple-800 text-white rounded-lg text-xs font-bold"
            >
              <Upload className="w-3.5 h-3.5" />
              <span>Upload Deliverables</span>
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 pt-3 border-t border-slate-100 text-xs">
          <div>
            <span className="text-[10px] uppercase text-slate-400 font-bold block">Submitted</span>
            <strong className="text-slate-900">{new Date(overview.submission_date).toLocaleDateString()}</strong>
          </div>
          <div>
            <span className="text-[10px] uppercase text-slate-400 font-bold block">Deadline</span>
            <strong className="text-slate-900">{overview.deadline || 'Not Set'}</strong>
          </div>
          <div>
            <span className="text-[10px] uppercase text-slate-400 font-bold block">Payable Amount</span>
            <strong className="text-slate-900">{overview.payable_amount != null ? `₹${overview.payable_amount}` : 'Pending Quote'}</strong>
          </div>
          <div>
            <span className="text-[10px] uppercase text-slate-400 font-bold block">Last Updated</span>
            <strong className="text-slate-900">{new Date(overview.updated_at).toLocaleDateString()}</strong>
          </div>
          <div>
            <span className="text-[10px] uppercase text-slate-400 font-bold block">Snapshot Version</span>
            <strong className="font-mono text-slate-900">v{orig.submission_version || 1} (schema {orig.schema_version || '1.0'})</strong>
          </div>
          <div>
            <span className="text-[10px] uppercase text-slate-400 font-bold block">Progress</span>
            <strong className="text-purple-700">{overview.progress_percent}%</strong>
          </div>
        </div>
      </div>

      {/* 10 Workspace Tabs */}
      <div className="flex overflow-x-auto border-b border-slate-200 gap-4">
        {WORKSPACE_TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-1.5 py-3 px-1 border-b-2 text-xs font-bold whitespace-nowrap transition ${
                active
                  ? 'border-purple-700 text-purple-700'
                  : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-bold text-slate-900">Submitted Manuscript Summary</h2>
            <dl className="divide-y divide-slate-100 text-xs">
              {serviceFields.slice(0, 6).map((f) => (
                <div key={f.key} className="py-2 grid grid-cols-3 gap-2">
                  <dt className="font-semibold text-slate-500">{f.label}</dt>
                  <dd className="col-span-2">{renderValue(f.value)}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-bold text-slate-900">Customer &amp; Compliance Metadata</h2>
            <dl className="divide-y divide-slate-100 text-xs">
              <div className="py-2 grid grid-cols-3 gap-2">
                <dt className="font-semibold text-slate-500">Customer Full Name</dt>
                <dd className="col-span-2 text-slate-900">{customer.name}</dd>
              </div>
              <div className="py-2 grid grid-cols-3 gap-2">
                <dt className="font-semibold text-slate-500">Customer Username</dt>
                <dd className="col-span-2 font-mono text-slate-900">{customer.username}</dd>
              </div>
              <div className="py-2 grid grid-cols-3 gap-2">
                <dt className="font-semibold text-slate-500">Customer Email</dt>
                <dd className="col-span-2 text-slate-900">{customer.email}</dd>
              </div>
              <div className="py-2 grid grid-cols-3 gap-2">
                <dt className="font-semibold text-slate-500">Original Work Confirmed</dt>
                <dd className="col-span-2 text-emerald-700 font-semibold">{orig.original_work_confirmed ? 'Confirmed' : 'No'}</dd>
              </div>
            </dl>
          </div>
        </div>
      )}

      {/* TAB 2: ORIGINAL SUBMISSION (READ-ONLY SNAPSHOT) */}
      {activeTab === 'original' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Immutable Original Submission Snapshot</h2>
              <p className="text-xs text-slate-500">
                Preserved read-only record from {orig.submitted_at ? new Date(orig.submitted_at).toLocaleString() : 'submission'}. Never overwritten by admin updates.
              </p>
            </div>
            <span className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 font-mono text-[11px] font-bold">
              Version {orig.submission_version || 1} • Schema {orig.schema_version || '1.0'}
            </span>
          </div>
          <dl className="divide-y divide-slate-100 text-xs">
            {serviceFields.map((f) => (
              <div key={f.key} className="py-3 grid grid-cols-1 sm:grid-cols-3 gap-2">
                <dt className="font-semibold text-slate-600">{f.label}</dt>
                <dd className="sm:col-span-2">{renderValue(f.value)}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}

      {/* TAB 3: UPLOADED DOCUMENTS */}
      {activeTab === 'documents' && (
        <div className="space-y-4">
          {tabLoading || !docsData ? (
            <div className="bg-white p-8 rounded-2xl border border-slate-200 text-center text-xs text-slate-500">
              <Loader2 className="w-5 h-5 animate-spin mx-auto mb-2" />
              Loading documents...
            </div>
          ) : (
            <>
              <div className="bg-white p-4 rounded-2xl border border-slate-200 flex flex-col lg:flex-row lg:items-center justify-between gap-3 text-xs">
                <div>
                  <p className="font-bold text-slate-900">
                    {docsData.total_files ?? docsData.documents?.length ?? 0} Document(s) •{' '}
                    {((docsData.total_size_bytes || 0) / (1024 * 1024)).toFixed(2)} MB Total
                  </p>
                  <p className="text-[11px] text-slate-500">
                    {overview.title} (Req #{overview.id}) • {customer.username} ({customer.email})
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <input
                    type="text"
                    value={docSearch}
                    onChange={(e) => setDocSearch(e.target.value)}
                    placeholder="Search filename or notes..."
                    className="px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs"
                  />
                  <select
                    value={docCategoryFilter}
                    onChange={(e) => setDocCategoryFilter(e.target.value)}
                    aria-label="Filter document category"
                    className="px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs"
                  >
                    <option value="">All Categories</option>
                    {Object.entries(CATEGORY_LABELS).map(([k, lbl]) => (
                      <option key={k} value={k}>
                        {lbl}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    disabled={zipDownloading || (docsData.total_files || 0) === 0}
                    onClick={async () => {
                      setZipDownloading(true);
                      try {
                        const blob = await adminApi.downloadWorkspaceDocumentsZip(customerId, requestId);
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `${overview.order_ref}_documents.zip`;
                        a.click();
                        URL.revokeObjectURL(url);
                      } catch {
                        setError('Failed to download ZIP archive.');
                      } finally {
                        setZipDownloading(false);
                      }
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-purple-700 hover:bg-purple-800 text-white rounded-lg font-bold disabled:opacity-50"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>{zipDownloading ? 'Preparing ZIP...' : 'Download All ZIP'}</span>
                  </button>
                </div>
              </div>

              {Object.entries(CATEGORY_LABELS)
                .filter(([catKey]) => !docCategoryFilter || docCategoryFilter === catKey)
                .map(([catKey, catLabel]) => {
                  const rawItems = docsData.categories?.[catKey] || [];
                  const items = rawItems.filter((d) => {
                    if (!docSearch.trim()) return true;
                    const q = docSearch.trim().toLowerCase();
                    return (
                      d.filename.toLowerCase().includes(q) ||
                      (d.instructions || '').toLowerCase().includes(q)
                    );
                  });
                  return (
                    <div key={catKey} className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
                      <div className="px-4 py-3 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">{catLabel}</h3>
                        <span className="text-[11px] font-semibold text-slate-500">{items.length} file(s)</span>
                      </div>
                      {items.length === 0 ? (
                        <p className="px-4 py-3 text-xs text-slate-400 italic">No files in this section.</p>
                      ) : (
                        <div className="divide-y divide-slate-100">
                          {items.map((doc) => (
                            <div key={doc.id} className="px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                              <div className="space-y-0.5">
                                <p className="font-semibold text-slate-900">{doc.filename}</p>
                                <p className="text-[11px] text-slate-500">
                                  {doc.mime_type} • {(doc.size_bytes / 1024).toFixed(1)} KB • v{doc.version_number} •{' '}
                                  {doc.validation_status} • Uploaded by {doc.uploaded_by || 'Customer'} on{' '}
                                  {new Date(doc.uploaded_at).toLocaleDateString()}
                                </p>
                                {doc.instructions && (
                                  <p className="text-[11px] text-slate-600 italic">Instructions: {doc.instructions}</p>
                                )}
                              </div>
                              <div className="flex items-center gap-2">
                                {doc.view_url && (
                                  <button
                                    type="button"
                                    onClick={() =>
                                      setPdfModal({
                                        open: true,
                                        title: doc.filename,
                                        viewUrl: doc.view_url,
                                        downloadUrl: resolveApiUrl(doc.download_url),
                                      })
                                    }
                                    className="inline-flex items-center gap-1 px-2.5 py-1 bg-indigo-50 text-indigo-700 rounded-lg font-semibold"
                                  >
                                    <Eye className="w-3.5 h-3.5" />
                                    <span>Preview PDF</span>
                                  </button>
                                )}
                                {!doc.view_url && doc.preview_available && docsData.preview_url && (
                                  <a
                                    href={resolveApiUrl(docsData.preview_url)}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1 px-2.5 py-1 bg-indigo-50 text-indigo-700 rounded-lg font-semibold"
                                  >
                                    <Eye className="w-3.5 h-3.5" />
                                    <span>Preview</span>
                                  </a>
                                )}
                                <a
                                  href={resolveApiUrl(doc.download_url)}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 bg-purple-50 text-purple-700 rounded-lg font-semibold"
                                >
                                  <Download className="w-3.5 h-3.5" />
                                  <span>Download</span>
                                </a>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
            </>
          )}
        </div>
      )}

      {/* TAB 4: RESEARCH REQUIREMENTS */}
      {activeTab === 'requirements' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Service-Specific Research &amp; Formatting Requirements</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            {serviceFields.map((f) => (
              <div key={f.key} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <span className="text-[10px] font-bold uppercase text-slate-500 block">{f.label}</span>
                <div>{renderValue(f.value)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: EDITORIAL WORKSPACE */}
      {activeTab === 'editorial' && (
        <form onSubmit={handleSaveEditorial} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Private Editorial Workspace</h2>
              <p className="text-xs text-slate-500">Internal notes and review observations are strictly private to administrators.</p>
            </div>
            <button
              type="submit"
              disabled={savingEditorial}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-purple-700 hover:bg-purple-800 text-white rounded-lg text-xs font-bold disabled:opacity-50"
            >
              <Save className="w-3.5 h-3.5" />
              <span>{savingEditorial ? 'Saving...' : 'Save Workspace'}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Editorial Status</label>
              <select
                value={editorialForm.status}
                onChange={(e) => setEditorialForm({ ...editorialForm, status: e.target.value })}
                className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5"
              >
                <option value="submitted">Submitted</option>
                <option value="approved">Approved</option>
                <option value="quoted">Quoted</option>
                <option value="in_progress">In Progress</option>
                <option value="ready">Ready</option>
                <option value="payment_submitted">Payment Submitted</option>
                <option value="paid">Paid</option>
                <option value="delivered">Delivered</option>
                <option value="revision_requested">Revision Requested</option>
                <option value="completed">Completed</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Deadline</label>
              <input
                type="date"
                value={editorialForm.deadline}
                onChange={(e) => setEditorialForm({ ...editorialForm, deadline: e.target.value })}
                className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Progress ({editorialForm.progress_percent}%)</label>
              <input
                type="range"
                min="0"
                max="100"
                value={editorialForm.progress_percent}
                onChange={(e) => setEditorialForm({ ...editorialForm, progress_percent: e.target.value })}
                className="w-full mt-2"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Private Internal Notes</label>
              <textarea
                rows={4}
                value={editorialForm.internal_notes}
                onChange={(e) => setEditorialForm({ ...editorialForm, internal_notes: e.target.value })}
                placeholder="Internal assignment details, style checks..."
                className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5"
              />
            </div>
            <div>
              <label className="block font-semibold text-slate-600 mb-1">Review Observations</label>
              <textarea
                rows={4}
                value={editorialForm.review_observations}
                onChange={(e) => setEditorialForm({ ...editorialForm, review_observations: e.target.value })}
                placeholder="Formatting, citation, and structural observations..."
                className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5"
              />
            </div>
          </div>

          <div className="space-y-2 text-xs">
            <label className="block font-semibold text-slate-600">Editorial Task Checklist</label>
            <div className="flex gap-2">
              <input
                type="text"
                value={newCheckItem}
                onChange={(e) => setNewCheckItem(e.target.value)}
                placeholder="Add editorial checklist task..."
                className="flex-1 bg-slate-50 border border-slate-300 rounded-lg px-3 py-2"
              />
              <button
                type="button"
                onClick={handleAddCheckItem}
                className="px-3 py-2 bg-slate-800 text-white rounded-lg font-semibold"
              >
                Add Task
              </button>
            </div>
            <div className="space-y-1.5 pt-2">
              {editorialForm.editorial_checklist.map((item, idx) => (
                <label key={idx} className="flex items-center gap-2 p-2 bg-slate-50 rounded-lg border border-slate-200">
                  <input
                    type="checkbox"
                    checked={!!item.done}
                    onChange={(e) => {
                      const next = [...editorialForm.editorial_checklist];
                      next[idx] = { ...next[idx], done: e.target.checked };
                      setEditorialForm({ ...editorialForm, editorial_checklist: next });
                    }}
                  />
                  <span className={item.done ? 'line-through text-slate-400' : 'text-slate-800'}>{item.label}</span>
                </label>
              ))}
            </div>
          </div>
        </form>
      )}

      {/* TAB 6: DELIVERABLES */}
      {activeTab === 'deliverables' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900">Deliverables &amp; Watermarked Preview</h2>
            <button
              type="button"
              onClick={() => setUploadOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-purple-700 text-white rounded-lg text-xs font-bold"
            >
              <Upload className="w-3.5 h-3.5" />
              <span>Upload Deliverables</span>
            </button>
          </div>
          {tabLoading || !docsData ? (
            <p className="text-xs text-slate-500">Loading deliverables...</p>
          ) : (
            <div className="space-y-3 text-xs">
              {docsData.preview_url && (
                <a
                  href={resolveApiUrl(docsData.preview_url)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-3 py-2 bg-indigo-50 text-indigo-700 rounded-lg font-bold"
                >
                  <Eye className="w-4 h-4" />
                  <span>View Watermarked Page-1 Preview</span>
                </a>
              )}
              {[...(docsData.categories?.final_deliverables || []), ...(docsData.categories?.revised_deliverables || [])].map((d) => (
                <div key={d.id} className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex items-center justify-between">
                  <div>
                    <p className="font-bold text-slate-900">{d.filename} (v{d.version_number})</p>
                    <p className="text-[11px] text-slate-500">{(d.size_bytes / 1024).toFixed(1)} KB • {new Date(d.uploaded_at).toLocaleString()}</p>
                  </div>
                  <a href={resolveApiUrl(d.download_url)} className="px-3 py-1.5 bg-purple-700 text-white rounded-lg font-bold">
                    Download
                  </a>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 7: PAYMENTS */}
      {activeTab === 'payments' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          {tabLoading || !paymentsData ? (
            <p className="text-xs text-slate-500">Loading manuscript payment ledger...</p>
          ) : (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs">
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="text-[10px] uppercase text-slate-400 font-bold block">Original Quoted</span>
                  <strong className="text-slate-900">₹{paymentsData.original_quoted_amount}</strong>
                </div>
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="text-[10px] uppercase text-slate-400 font-bold block">Discount</span>
                  <strong className="text-slate-900">₹{paymentsData.discount_amount}</strong>
                </div>
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <span className="text-[10px] uppercase text-slate-400 font-bold block">Accepted Payable</span>
                  <strong className="text-slate-900">₹{paymentsData.accepted_payable_amount}</strong>
                </div>
                <div className="p-3 bg-emerald-50 rounded-xl border border-emerald-200">
                  <span className="text-[10px] uppercase text-emerald-700 font-bold block">Verified Received</span>
                  <strong className="text-emerald-900">₹{paymentsData.received_amount}</strong>
                </div>
                <div className="p-3 bg-amber-50 rounded-xl border border-amber-200">
                  <span className="text-[10px] uppercase text-amber-700 font-bold block">Outstanding</span>
                  <strong className="text-amber-900">₹{paymentsData.outstanding_balance}</strong>
                </div>
              </div>
              <div className="text-xs text-slate-600 space-y-1">
                <p>Provider: <strong className="uppercase">{paymentsData.payment_provider || 'razorpay'}</strong> ({paymentsData.payment_environment || 'test'})</p>
                {paymentsData.razorpay_order_id && (
                  <p>Razorpay Order ID: <code className="bg-slate-100 px-2 py-0.5 rounded">{paymentsData.razorpay_order_id}</code></p>
                )}
                {paymentsData.razorpay_payment_id && (
                  <p>Razorpay Payment ID: <code className="bg-slate-100 px-2 py-0.5 rounded">{paymentsData.razorpay_payment_id}</code></p>
                )}
                <p>Receipt Number: <strong>{paymentsData.receipt_number || paymentsData.invoice_number || 'Not Issued Yet'}</strong></p>
                {paymentsData.refund_amount > 0 && (
                  <p className="text-red-700 font-semibold">Refunded: ₹{paymentsData.refund_amount} ({paymentsData.refund_reason || 'No reason'})</p>
                )}
              </div>
              {paymentsData.payment?.transactions?.length > 0 && (
                <div className="border-t border-slate-100 pt-3 space-y-2">
                  <h3 className="text-xs font-bold uppercase text-slate-500">UTR Transactions</h3>
                  {paymentsData.payment.transactions.map((t) => (
                    <div key={t.id} className="p-3 bg-slate-50 rounded-xl border border-slate-200 flex items-center justify-between text-xs">
                      <div>
                        <span className="font-mono font-bold text-slate-900">UTR {t.utr}</span>
                        <span className="ml-2 text-slate-500">Claimed ₹{t.claimed_amount} • Received ₹{t.received_amount}</span>
                      </div>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-200 text-slate-800">{t.status}</span>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* TAB 8: MESSAGES */}
      {activeTab === 'messages' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Customer Communication (Marginly Academic Team)</h2>
          {tabLoading || !messagesData ? (
            <p className="text-xs text-slate-500">Loading messages...</p>
          ) : (
            <div className="space-y-3 max-h-96 overflow-y-auto">
              {messagesData.messages.length === 0 ? (
                <p className="text-xs text-slate-400 italic">No messages exchanged yet.</p>
              ) : (
                messagesData.messages.map((m) => (
                  <div key={m.id} className={`p-3 rounded-xl text-xs ${m.sender_role === 'admin' ? 'bg-purple-50 border border-purple-200' : 'bg-slate-50 border border-slate-200'}`}>
                    <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                      <strong className="text-slate-900">{m.author_name} ({m.sender_role})</strong>
                      <span>{new Date(m.created_at).toLocaleString()}</span>
                    </div>
                    <p className="text-slate-800 whitespace-pre-wrap">{m.message}</p>
                  </div>
                ))
              )}
            </div>
          )}
          <form onSubmit={handleSendReply} className="flex gap-2 pt-2">
            <input
              type="text"
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder="Reply as Marginly Academic Team..."
              className="flex-1 text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2"
            />
            <button type="submit" className="inline-flex items-center gap-1 px-4 py-2 bg-purple-700 text-white rounded-lg text-xs font-bold">
              <Send className="w-3.5 h-3.5" />
              <span>Send</span>
            </button>
          </form>
        </div>
      )}

      {/* TAB 9: REVISIONS */}
      {activeTab === 'revisions' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Revision History</h2>
          <form onSubmit={handleCreateRevision} className="flex gap-2">
            <input
              type="text"
              value={revInstructions}
              onChange={(e) => setRevInstructions(e.target.value)}
              placeholder="Record revision instructions..."
              className="flex-1 text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2"
            />
            <button type="submit" className="px-4 py-2 bg-purple-700 text-white rounded-lg text-xs font-bold">
              Log Revision
            </button>
          </form>
          {tabLoading || !revisionsData ? (
            <p className="text-xs text-slate-500">Loading revisions...</p>
          ) : revisionsData.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No revisions recorded for this manuscript.</p>
          ) : (
            <div className="space-y-3 text-xs">
              {revisionsData.map((rev) => (
                <div key={rev.id} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="flex items-center justify-between">
                    <strong>Revision #{rev.revision_number}</strong>
                    <select
                      value={rev.status}
                      onChange={async (e) => {
                        await adminApi.updateWorkspaceRevision(customerId, requestId, rev.id, e.target.value);
                        loadTab('revisions', true);
                      }}
                      className="text-xs bg-white border border-slate-300 rounded px-2 py-1"
                    >
                      <option value="requested">Requested</option>
                      <option value="in_progress">In Progress</option>
                      <option value="completed">Completed</option>
                    </select>
                  </div>
                  <p className="text-slate-700">{rev.instructions}</p>
                  <p className="text-[11px] text-slate-400">
                    Requested {new Date(rev.requested_at).toLocaleString()}
                    {rev.completed_at ? ` • Completed ${new Date(rev.completed_at).toLocaleString()}` : ''}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 10: ACTIVITY TIMELINE */}
      {activeTab === 'timeline' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <h2 className="text-sm font-bold text-slate-900">Manuscript Activity Timeline</h2>
          {tabLoading || !timelineData ? (
            <p className="text-xs text-slate-500">Loading timeline...</p>
          ) : timelineData.length === 0 ? (
            <p className="text-xs text-slate-400 italic">No events recorded yet.</p>
          ) : (
            <div className="space-y-3 text-xs">
              {timelineData.map((ev) => (
                <div key={ev.id} className="p-3 bg-slate-50 border border-slate-200 rounded-xl flex items-start justify-between gap-4">
                  <div>
                    <span className="font-bold text-purple-800">{ev.action}</span>
                    <p className="text-slate-700 mt-0.5">{ev.details}</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">Actor: {ev.actor}</p>
                  </div>
                  <span className="text-[11px] text-slate-400 whitespace-nowrap inline-flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {new Date(ev.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <DeliverablesUploadModal
        open={uploadOpen}
        reqId={Number(requestId)}
        onClose={() => setUploadOpen(false)}
        onSuccess={() => {
          setUploadOpen(false);
          setSuccess('Deliverables uploaded and preview generated.');
          loadWorkspace();
          loadTab('documents', true);
        }}
      />

      <PdfPreviewModal
        open={pdfModal.open}
        title={pdfModal.title}
        viewUrl={pdfModal.viewUrl}
        downloadUrl={pdfModal.downloadUrl}
        onClose={() => setPdfModal({ open: false, title: '', viewUrl: '', downloadUrl: '' })}
      />
    </div>
  );
};

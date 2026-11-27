import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { requestsApi } from '../api/requests';
import { paymentsApi } from '../api/payments';
import { useAuth } from '../context/AuthContext';
import { StatusTracker } from '../components/StatusTracker';
import { FileUploader } from '../components/FileUploader';
import { CommentThread } from '../components/CommentThread';
import {
  FileText,
  Download,
  CreditCard,
  CheckCircle2,
  AlertCircle,
  Calendar,
  Building,
  Layers,
  ArrowLeft,
  PackageCheck,
  Loader2,
  ShieldCheck,
  Lock,
  Eye,
  X,
  FileCheck,
  QrCode,
  UploadCloud,
  Clock
} from 'lucide-react';

export const RequestDetail = () => {
  const { id } = useParams();
  const { user } = useAuth();
  const [request, setRequest] = useState(null);
  const [paymentRecord, setPaymentRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState(null);
  const [error, setError] = useState('');
  const [successPaymentMsg, setSuccessPaymentMsg] = useState('');

  // Payment QR Modal states
  const [payModalOpen, setPayModalOpen] = useState(false);
  const [utrNumber, setUtrNumber] = useState('');
  const [proofFile, setProofFile] = useState(null);
  const [submittingUtr, setSubmittingUtr] = useState(false);

  // Page 1 Preview Modal State
  const [previewModalOpen, setPreviewModalOpen] = useState(false);
  const [previewData, setPreviewData] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  const fetchDetails = async () => {
    try {
      const data = await requestsApi.getRequestById(id);
      setRequest(data);
      try {
        const pData = await paymentsApi.getPaymentDetails(id);
        setPaymentRecord(pData);
      } catch (pErr) {
        setPaymentRecord(null);
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load request details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDetails();
  }, [id]);

  const handleSubmitUtr = async (e) => {
    e.preventDefault();
    if (!utrNumber.trim() || utrNumber.trim().length < 6) {
      setError('Please enter a valid 12-digit UPI / UTR Transaction Reference Number.');
      return;
    }
    setSubmittingUtr(true);
    setError('');
    try {
      await paymentsApi.submitUtr(request.id, utrNumber.trim(), 'UPI_PHONEPE');
      if (proofFile) {
        await paymentsApi.uploadProof(request.id, proofFile);
      }
      setSuccessPaymentMsg('UTR Reference submitted! Our editorial team will verify against bank records and approve your payment.');
      setPayModalOpen(false);
      setUtrNumber('');
      setProofFile(null);
      await fetchDetails();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit UTR. Please try again.');
    } finally {
      setSubmittingUtr(false);
    }
  };

  const handleDownload = async (file) => {
    setDownloadingId(file.id);
    setError('');
    try {
      await requestsApi.downloadFile(file.id, file.original_filename);
    } catch (err) {
      setError(err.response?.data?.detail || 'Download locked. Complete payment to access this document.');
    } finally {
      setDownloadingId(null);
    }
  };

  const handleOpenPage1Preview = async (fileId) => {
    setPreviewLoading(true);
    setPreviewModalOpen(true);
    setError('');
    try {
      const data = await requestsApi.getFilePreview(fileId);
      setPreviewData(data);
    } catch (err) {
      setError('Could not load Page 1 preview.');
      setPreviewModalOpen(false);
    } finally {
      setPreviewLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="py-24 text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-brand-600 mx-auto"></div>
        <p className="text-xs text-slate-500 mt-3">Fetching manuscript review status...</p>
      </div>
    );
  }

  if (error && !request) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-12 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
        <h2 className="text-lg font-bold text-slate-900">{error || 'Submission not found'}</h2>
        <Link to="/dashboard" className="text-sm font-semibold text-brand-600 mt-4 inline-block">
          &larr; Return to Dashboard
        </Link>
      </div>
    );
  }

  const isPaid = ['paid', 'in_progress', 'delivered', 'completed'].includes(request.status);
  const isPendingVerification = request.status === 'payment_verification_pending';
  const deliveryFiles = request.files.filter((f) => f.kind === 'delivery');
  const userFiles = request.files.filter((f) => f.kind !== 'delivery');

  return (
    <div className="max-w-6xl mx-auto px-4 py-10 sm:px-6">
      <div className="mb-6">
        <Link to="/dashboard" className="inline-flex items-center space-x-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 transition">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Submissions</span>
        </Link>
      </div>

      {successPaymentMsg && (
        <div className="mb-6 p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs font-medium flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span>{successPaymentMsg}</span>
        </div>
      )}

      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-800 rounded-xl text-xs font-medium flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Header card with status tracker */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm mb-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-100">
          <div>
            <div className="flex items-center space-x-2 mb-2">
              <span className="text-xs font-extrabold uppercase tracking-wider text-brand-700 bg-brand-50 px-2.5 py-0.5 rounded-full border border-brand-200">
                {request.service_type}
              </span>
              <span className="text-xs text-slate-400">Request ID #{request.id}</span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 leading-tight">
              {request.title}
            </h1>
            {request.co_authors && (
              <p className="text-xs text-slate-500 mt-1">Co-Authors: {request.co_authors}</p>
            )}
          </div>

          <div className="p-4 bg-slate-50 rounded-xl border border-slate-200/80 text-left md:text-right flex-shrink-0">
            <span className="text-[11px] font-semibold uppercase text-slate-500 block">Editorial Fee</span>
            <p className="text-2xl font-black text-slate-900">
              {request.price ? `₹${request.price.toLocaleString()}` : 'Quote Pending'}
            </p>
          </div>
        </div>

        {/* Status Stepper */}
        <div className="pt-6">
          <StatusTracker status={request.status} />
        </div>

        {/* Action Prompt when Price is Set (PhonePe QR Trigger) */}
        {request.status === 'price_set' && (
          <div className="mt-6 p-5 bg-purple-50 border-2 border-purple-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h4 className="text-sm font-bold text-purple-900 flex items-center space-x-1.5">
                <QrCode className="w-4 h-4 text-purple-700" />
                <span>Editorial Quote Finalized — Scan QR & Pay via UPI</span>
              </h4>
              <p className="text-xs text-purple-700 mt-1">
                Scan our official PhonePe QR code to pay ₹{request.price?.toLocaleString()} INR. Once paid, submit your 12-digit UTR reference to unlock complete deliverables.
              </p>
              {paymentRecord?.admin_notes && (
                <p className="text-xs font-semibold text-red-600 mt-1 bg-red-50 p-2 rounded border border-red-200">
                  Previous submission note: {paymentRecord.admin_notes}
                </p>
              )}
            </div>
            <button
              onClick={() => setPayModalOpen(true)}
              className="px-6 py-3 bg-purple-600 hover:bg-purple-700 text-white font-bold rounded-xl text-sm transition shadow-md flex items-center justify-center space-x-2 flex-shrink-0"
            >
              <QrCode className="w-4 h-4" />
              <span>Scan QR & Pay ₹{request.price?.toLocaleString()}</span>
            </button>
          </div>
        )}

        {/* Verification Pending Banner */}
        {isPendingVerification && (
          <div className="mt-6 p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-center space-x-3 text-amber-900">
            <Clock className="w-5 h-5 text-amber-600 flex-shrink-0 animate-pulse" />
            <div className="text-xs">
              <span className="font-bold">Payment Verification In Progress</span>
              <p className="text-amber-700 mt-0.5">
                UTR: <strong>{paymentRecord?.utr_number || 'Submitted'}</strong> — Our finance reviewer is matching your payment on the bank statement. Deliverables will unlock immediately upon approval.
              </p>
            </div>
          </div>
        )}

        {/* Confirmation banner if paid */}
        {isPaid && (
          <div className="mt-6 p-4 bg-indigo-50 border border-indigo-200 rounded-xl flex items-center space-x-3 text-indigo-900">
            <CheckCircle2 className="w-5 h-5 text-indigo-600 flex-shrink-0" />
            <div className="text-xs">
              <span className="font-bold">Editorial Fee Confirmed & Verified (₹{request.price?.toLocaleString()})</span>
              <p className="text-indigo-700 mt-0.5">Full access to reviewed manuscripts and editorial reports is unlocked.</p>
            </div>
          </div>
        )}
      </div>

      {/* Deliverables Section with Payment-Gated Access */}
      {deliveryFiles.length > 0 && (
        <div className="bg-white border-2 border-brand-200 rounded-2xl p-6 shadow-sm mb-8">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-4">
            <div className="flex items-center space-x-2 text-slate-900">
              <PackageCheck className="w-6 h-6 text-brand-600" />
              <h3 className="text-base font-bold">Editorial Deliverables & Reviewed Manuscripts</h3>
            </div>
            {!isPaid && (
              <span className="text-xs font-bold text-amber-700 bg-amber-50 border border-amber-200 px-3 py-1 rounded-full flex items-center space-x-1.5">
                <Lock className="w-3.5 h-3.5 text-amber-600" />
                <span>Page 1 Preview Available (Pay to Unlock Full)</span>
              </span>
            )}
            {isPaid && (
              <span className="text-xs font-bold text-emerald-700 bg-emerald-50 border border-emerald-200 px-3 py-1 rounded-full flex items-center space-x-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                <span>Full Access Unlocked</span>
              </span>
            )}
          </div>

          <div className="space-y-3">
            {deliveryFiles.map((file) => (
              <div key={file.id} className="bg-slate-50 p-4 rounded-xl border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center space-x-3">
                  <FileText className={`w-6 h-6 ${isPaid ? 'text-emerald-600' : 'text-slate-400'}`} />
                  <div>
                    <p className="text-xs font-bold text-slate-800">{file.original_filename}</p>
                    <div className="flex items-center space-x-2 text-[10px] text-slate-400 mt-0.5">
                      <span>Delivered {new Date(file.created_at).toLocaleDateString()}</span>
                      <span>•</span>
                      <span>{isPaid ? 'Full File Available' : 'First Page Visible Only'}</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => handleOpenPage1Preview(file.id)}
                    className="inline-flex items-center space-x-1 px-3 py-1.5 bg-white hover:bg-slate-100 border border-slate-300 text-slate-700 text-xs font-semibold rounded-lg transition shadow-sm"
                  >
                    <Eye className="w-3.5 h-3.5 text-brand-600" />
                    <span>View Page 1 Preview</span>
                  </button>

                  {isPaid ? (
                    <button
                      onClick={() => handleDownload(file)}
                      disabled={downloadingId === file.id}
                      className="inline-flex items-center space-x-1.5 px-4 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-lg transition shadow-sm"
                    >
                      {downloadingId === file.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                      <span>Download Full Deliverable</span>
                    </button>
                  ) : (
                    <button
                      onClick={() => setPayModalOpen(true)}
                      className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold rounded-lg transition shadow-sm"
                    >
                      <Lock className="w-3.5 h-3.5" />
                      <span>Unlock (Pay ₹{request.price?.toLocaleString()})</span>
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Two Column Layout: Details & Files on Left, Comment Thread on Right */}
      <div className="grid lg:grid-cols-5 gap-8">
        <div className="lg:col-span-3 space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-900 pb-2 border-b border-slate-100">
              Manuscript Details
            </h3>

            <div className="grid sm:grid-cols-2 gap-4 text-xs">
              <div>
                <span className="text-slate-400 font-medium">Research Discipline</span>
                <p className="font-semibold text-slate-800 mt-0.5">{request.research_area}</p>
              </div>
              <div>
                <span className="text-slate-400 font-medium">Author Contact</span>
                <p className="font-semibold text-slate-800 mt-0.5">{request.contact_email}</p>
              </div>

              {request.university && (
                <div className="flex items-start space-x-2">
                  <Building className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <span className="text-slate-400 font-medium">University / Institution</span>
                    <p className="font-semibold text-slate-800 mt-0.5">{request.university}</p>
                  </div>
                </div>
              )}

              {request.page_count && (
                <div className="flex items-start space-x-2">
                  <Layers className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <span className="text-slate-400 font-medium">Page Count</span>
                    <p className="font-semibold text-slate-800 mt-0.5">{request.page_count} pages</p>
                  </div>
                </div>
              )}

              {request.deadline && (
                <div className="flex items-start space-x-2">
                  <Calendar className="w-4 h-4 text-slate-400 mt-0.5 flex-shrink-0" />
                  <div>
                    <span className="text-slate-400 font-medium">Target Deadline</span>
                    <p className="font-semibold text-slate-800 mt-0.5">{request.deadline}</p>
                  </div>
                </div>
              )}
            </div>

            {request.requirements && (
              <div className="pt-3 border-t border-slate-100">
                <span className="text-xs text-slate-400 font-medium">Specific Style & Formatting Guidelines</span>
                <p className="text-xs font-medium text-slate-700 mt-1 bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                  {request.requirements}
                </p>
              </div>
            )}

            <div className="pt-3 border-t border-slate-100">
              <span className="text-xs text-slate-400 font-medium">Abstract & Submission Notes</span>
              <p className="text-xs text-slate-700 mt-1 whitespace-pre-wrap leading-relaxed">
                {request.details}
              </p>
            </div>
          </div>

          {/* Attached Files List */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 pb-3 border-b border-slate-100 mb-4">
              Author Uploaded Drafts & Materials ({userFiles.length})
            </h3>

            {userFiles.length === 0 ? (
              <p className="text-xs text-slate-400 py-4 text-center">No author drafts attached.</p>
            ) : (
              <div className="space-y-2 mb-6">
                {userFiles.map((file) => (
                  <div key={file.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-200">
                    <div className="flex items-center space-x-3">
                      <FileText className="w-5 h-5 text-brand-600" />
                      <div>
                        <p className="text-xs font-semibold text-slate-800 truncate max-w-xs">{file.original_filename}</p>
                        <div className="flex items-center space-x-2 text-[10px] text-slate-400">
                          <span className="uppercase font-bold text-slate-500">{file.kind}</span>
                          <span>•</span>
                          <span>{file.size_bytes ? `${(file.size_bytes / 1024).toFixed(0)} KB` : 'Attached'}</span>
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={() => handleDownload(file)}
                      disabled={downloadingId === file.id}
                      className="p-2 text-slate-500 hover:text-brand-600 transition"
                      title="Download File"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}

            <FileUploader
              requestId={request.id}
              onUploadSuccess={fetchDetails}
              allowedKinds={['draft', 'photo', 'result', 'other']}
            />
          </div>
        </div>

        <div className="lg:col-span-2">
          <CommentThread
            requestId={request.id}
            comments={request.comments}
            onCommentAdded={fetchDetails}
          />
        </div>
      </div>

      {/* PhonePe QR Code Payment Modal */}
      {payModalOpen && (
        <div className="fixed inset-0 bg-slate-900/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 sm:p-8 shadow-2xl border border-slate-200 flex flex-col max-h-[92vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-4">
              <div className="flex items-center space-x-2">
                <QrCode className="w-5 h-5 text-purple-600" />
                <h3 className="text-base font-bold text-slate-900">PhonePe / UPI Direct Payment</h3>
              </div>
              <button
                onClick={() => setPayModalOpen(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="text-center space-y-3">
              <div className="bg-purple-50 p-3 rounded-xl border border-purple-200 inline-block mx-auto">
                <span className="text-[11px] font-bold uppercase tracking-wider text-purple-700 block">Amount to Pay</span>
                <span className="text-3xl font-black text-purple-950">₹{request.price?.toLocaleString()}</span>
              </div>

              {/* High-Resolution PhonePe QR Code Card */}
              <div className="bg-black p-4 rounded-2xl shadow-md border-2 border-purple-500 max-w-[280px] mx-auto">
                <img
                  src="/payment-qr.jpg"
                  alt="PhonePe QR Code - Jay Thakare"
                  className="w-full h-auto rounded-xl object-contain"
                />
              </div>

              <div className="bg-slate-50 p-3 rounded-xl border border-slate-200 text-left text-xs space-y-1">
                <p className="font-bold text-slate-800">Scan & Pay Instructions:</p>
                <p className="text-slate-600">1. Open <strong>PhonePe</strong>, <strong>Google Pay</strong>, or <strong>Paytm</strong> on your phone.</p>
                <p className="text-slate-600">2. Scan the QR code above and transfer exact amount: <strong>₹{request.price?.toLocaleString()}</strong>.</p>
                <p className="text-slate-600">3. Copy the 12-digit <strong>UTR / UPI Transaction ID</strong> from your payment success screen and paste below.</p>
              </div>

              {/* UTR Submission Form */}
              <form onSubmit={handleSubmitUtr} className="pt-2 text-left space-y-3">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 mb-1">
                    Enter 12-Digit UPI Reference / UTR Number *
                  </label>
                  <input
                    type="text"
                    required
                    value={utrNumber}
                    onChange={(e) => setUtrNumber(e.target.value)}
                    placeholder="e.g. 432198765432"
                    className="w-full text-sm font-mono font-bold bg-white border border-slate-300 rounded-lg px-3.5 py-2.5 focus:outline-none focus:ring-2 focus:ring-purple-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1">
                    Upload Payment Screenshot Proof (Optional)
                  </label>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={(e) => setProofFile(e.target.files?.[0] || null)}
                    className="text-xs file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-purple-50 file:text-purple-700 hover:file:bg-purple-100"
                  />
                </div>

                <div className="pt-2 flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setPayModalOpen(false)}
                    className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg transition"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submittingUtr || !utrNumber.trim()}
                    className="px-5 py-2.5 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white font-bold text-xs rounded-lg transition shadow-md flex items-center space-x-1.5"
                  >
                    {submittingUtr ? <Loader2 className="w-4 h-4 animate-spin" /> : <ShieldCheck className="w-4 h-4" />}
                    <span>Submit Payment Reference</span>
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Page 1 Preview Modal */}
      {previewModalOpen && (
        <div className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 sm:p-8 shadow-2xl border border-slate-200 flex flex-col max-h-[90vh]">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <div className="flex items-center space-x-2">
                <FileCheck className="w-5 h-5 text-brand-600" />
                <h3 className="text-base font-bold text-slate-900">Manuscript Page 1 Sample Preview</h3>
              </div>
              <button
                onClick={() => setPreviewModalOpen(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {previewLoading ? (
              <div className="py-20 text-center">
                <Loader2 className="w-8 h-8 text-brand-600 animate-spin mx-auto" />
                <p className="text-xs text-slate-500 mt-2">Rendering Page 1 excerpt...</p>
              </div>
            ) : previewData ? (
              <div className="flex-1 overflow-y-auto py-6 space-y-6">
                <div className="border border-slate-300 rounded-xl p-8 bg-white shadow-inner relative overflow-hidden font-serif">
                  <div className="absolute inset-0 flex items-center justify-center pointer-events-none select-none opacity-[0.06] rotate-[-25deg]">
                    <span className="text-4xl font-black uppercase text-slate-900 text-center leading-relaxed">
                      SCHOLARDESK PREVIEW<br />PAGE 1 ONLY<br />PAY TO UNLOCK FULL
                    </span>
                  </div>

                  <div className="relative z-10 space-y-4">
                    <div className="text-center pb-4 border-b border-slate-200">
                      <span className="text-[10px] uppercase font-sans font-extrabold tracking-widest text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
                        Page 1 of {previewData.total_pages}
                      </span>
                      <h2 className="text-lg font-bold text-slate-900 mt-3 font-sans leading-snug">
                        {previewData.title}
                      </h2>
                      <p className="text-xs text-slate-500 font-sans mt-1">
                        Author Contact: {previewData.author_contact} {previewData.co_authors && `• ${previewData.co_authors}`}
                      </p>
                      <p className="text-[11px] text-slate-400 font-sans mt-0.5">Field: {previewData.research_area}</p>
                    </div>

                    <div className="text-xs leading-relaxed text-slate-700 whitespace-pre-wrap">
                      <strong className="block font-sans text-xs uppercase tracking-wide text-slate-900 mb-1">
                        1. Introduction & Abstract Excerpt
                      </strong>
                      {previewData.preview_text}
                    </div>
                  </div>
                </div>

                <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-center justify-between gap-4">
                  <div className="flex items-center space-x-2 text-amber-900 text-xs">
                    <Lock className="w-4 h-4 text-amber-700 flex-shrink-0" />
                    <span>Pages 2+ and complete editorial feedback files are locked until payment.</span>
                  </div>
                  {!isPaid && (
                    <button
                      onClick={() => { setPreviewModalOpen(false); setPayModalOpen(true); }}
                      className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white font-bold text-xs rounded-lg transition shadow-sm flex items-center space-x-1.5 flex-shrink-0"
                    >
                      <QrCode className="w-3.5 h-3.5" />
                      <span>Scan & Pay (₹{request.price?.toLocaleString()})</span>
                    </button>
                  )}
                </div>
              </div>
            ) : null}

            <div className="pt-4 border-t border-slate-100 flex justify-end">
              <button
                onClick={() => setPreviewModalOpen(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg transition"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

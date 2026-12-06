import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { requestsApi } from '../api/requests';
import { paymentsApi } from '../api/payments';
import { resolveApiUrl } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { 
  FileText, 
  Clock, 
  CheckCircle2, 
  AlertCircle, 
  ArrowLeft, 
  Download, 
  Send, 
  CreditCard, 
  ShieldCheck, 
  Eye, 
  Lock,
  MessageSquare
} from 'lucide-react';

export const RequestDetail = () => {
  const { id } = useParams();
  const { user, isAdmin } = useAuth();
  const [request, setRequest] = useState(null);
  const [paymentInfo, setPaymentInfo] = useState(null);
  const [deliverables, setDeliverables] = useState([]);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Payment form state
  const [utr, setUtr] = useState('');
  const [amountPaid, setAmountPaid] = useState('');
  const [screenshotFile, setScreenshotFile] = useState(null);
  const [paymentError, setPaymentError] = useState('');

  const fetchDetails = async () => {
    try {
      const data = await requestsApi.getRequestDetail(id);
      setRequest(data);
      if (['ready', 'payment_submitted', 'paid', 'delivered'].includes(data.status)) {
        try {
          const pInfo = await paymentsApi.getPaymentInfo(id);
          setPaymentInfo(pInfo);
          setAmountPaid(pInfo.price ? pInfo.price.toString() : '');
        } catch (e) {
          console.warn("Could not fetch payment info:", e);
        }
      }
      if (['paid', 'delivered'].includes(data.status)) {
        try {
          const delivData = await requestsApi.getDeliverables(id);
          setDeliverables(delivData.deliverables || []);
        } catch (e) {
          console.warn("Could not fetch deliverables:", e);
        }
      }
      const commData = await requestsApi.getComments(id);
      setComments(commData);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load request details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDetails();
  }, [id]);

  const handleCommentSubmit = async (e) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    try {
      const added = await requestsApi.addComment(id, newComment.trim());
      setComments([...comments, added]);
      setNewComment('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to post comment.');
    }
  };

  const handlePaymentSubmit = async (e) => {
    e.preventDefault();
    setPaymentError('');
    if (!utr || utr.trim().length !== 12 || !/^\d+$/.test(utr.trim())) {
      setPaymentError('UTR transaction reference must be exactly 12 numeric digits.');
      return;
    }

    setActionLoading(true);
    try {
      const formData = new FormData();
      formData.append('request_id', id);
      formData.append('utr', utr.trim());
      formData.append('amount', amountPaid);
      if (screenshotFile) {
        formData.append('screenshot', screenshotFile);
      }

      await paymentsApi.submitUtr(formData);
      setSuccessMsg('Payment submitted successfully! Our editorial team is reconciling your UTR.');
      setUtr('');
      fetchDetails();
    } catch (err) {
      setPaymentError(err.response?.data?.detail || 'Failed to submit payment details.');
    } finally {
      setActionLoading(false);
    }
  };

  const getStatusBadge = (st) => {
    const map = {
      submitted: { label: 'Under Review', bg: 'bg-amber-100 text-amber-800' },
      approved: { label: 'Approved (Ready in ~24h)', bg: 'bg-blue-100 text-blue-800' },
      rejected: { label: 'Rejected', bg: 'bg-red-100 text-red-800' },
      quoted: { label: 'Quote Issued', bg: 'bg-purple-100 text-purple-800 font-bold' },
      in_progress: { label: 'Editing in Progress', bg: 'bg-cyan-100 text-cyan-800 font-bold' },
      ready: { label: 'Ready — Payment Required', bg: 'bg-indigo-100 text-indigo-800 font-bold' },
      payment_submitted: { label: 'UTR Submitted (Verifying)', bg: 'bg-orange-100 text-orange-800 font-bold' },
      paid: { label: 'Paid & Unlocked', bg: 'bg-emerald-100 text-emerald-800 font-bold' },
      delivered: { label: 'Delivered', bg: 'bg-emerald-100 text-emerald-800 font-bold' },
    };
    const c = map[st] || { label: st, bg: 'bg-slate-100 text-slate-700' };
    return <span className={`px-3 py-1 rounded-full text-xs font-semibold ${c.bg}`}>{c.label}</span>;
  };

  if (loading) {
    return (
      <div className="py-24 text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-brand-600 mx-auto"></div>
        <p className="text-xs text-slate-500 mt-3">Loading research request details...</p>
      </div>
    );
  }

  if (error || !request) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-16 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
        <h2 className="text-xl font-bold text-slate-900">Request Not Found</h2>
        <p className="text-xs text-slate-500 mt-1 mb-6">{error || 'This manuscript does not exist or you do not have permission to view it.'}</p>
        <Link to="/dashboard" className="px-4 py-2 bg-brand-600 text-white text-xs font-semibold rounded-lg">
          Back to My Requests
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-10 sm:px-6 space-y-8">
      {/* Top Navigation & Status */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Link to="/dashboard" className="inline-flex items-center space-x-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 mb-2">
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to My Submissions</span>
          </Link>
          <div className="flex items-center space-x-3">
            <span className="text-xs font-black tracking-wider uppercase text-brand-700 bg-brand-50 px-2.5 py-1 rounded-md border border-brand-200">
              {request.order_ref}
            </span>
            {getStatusBadge(request.status)}
          </div>
          <h1 className="text-2xl font-bold text-slate-900 mt-2">{request.title}</h1>
        </div>

        <div className="text-left sm:text-right">
          <span className="text-[10px] uppercase font-bold text-slate-400 block tracking-wider">Editorial Fee</span>
          <span className="text-2xl font-black text-slate-900">
            {request.price ? `₹${request.price.toLocaleString()}` : 'Quote Pending'}
          </span>
        </div>
      </div>

      {successMsg && (
        <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Rejection Alert */}
      {request.status === 'rejected' && (
        <div className="p-5 bg-red-50 border border-red-200 rounded-xl text-red-900">
          <div className="flex items-start space-x-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-red-900">Manuscript Not Accepted</p>
              <p className="text-xs text-red-800 mt-1">
                <strong>Reason:</strong> {request.rejection_reason || 'Does not match editorial scope.'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Turnaround Notice */}
      {['approved', 'quoted', 'in_progress'].includes(request.status) && (
        <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl text-blue-900 flex items-center space-x-3">
          <Clock className="w-5 h-5 text-blue-600 flex-shrink-0" />
          <div className="text-xs">
            <span className="font-bold">Turnaround in Progress: </span>
            <span>
              Your manuscript is being reviewed and edited by the Marginly academic team.
              {request.deadline ? ` Target deadline: ${request.deadline}.` : ' Delivery timeline will be confirmed shortly.'}
            </span>
          </div>
        </div>
      )}

      {/* SECTION 1: PAYMENT & WATERMARKED PREVIEW (When Ready) */}
      {['ready', 'payment_submitted'].includes(request.status) && paymentInfo && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900 flex items-center space-x-2">
                <CreditCard className="w-5 h-5 text-brand-600" />
                <span>Editorial Work Ready — Payment & Verification</span>
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Scan the UPI QR code, pay the exact fee of ₹{paymentInfo.price}, and submit your 12-digit UTR.
              </p>
            </div>
            {request.has_preview && paymentInfo.preview_url && (
              <a
                href={resolveApiUrl(paymentInfo.preview_url)}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center space-x-2 px-3.5 py-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 rounded-lg text-xs font-bold border border-indigo-200 transition"
              >
                <Eye className="w-4 h-4 text-indigo-600" />
                <span>View Watermarked Page-1 Preview</span>
              </a>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-start">
            {/* QR Code and Instructions */}
            <div className="bg-slate-50 p-5 rounded-xl border border-slate-200 text-center">
              <p className="text-xs font-bold uppercase text-slate-500 tracking-wider mb-2">Scan with Any UPI App</p>
              <img
                src={resolveApiUrl(paymentInfo.qr_url)}
                alt="Marginly UPI Payment QR"
                className="w-48 h-48 mx-auto rounded-lg shadow-sm border border-slate-300 object-contain bg-white p-2"
              />
              <div className="mt-3 text-xs space-y-1">
                <p className="text-slate-600">UPI ID: <strong className="text-slate-900 font-mono">{paymentInfo.upi_id}</strong></p>
                <p className="text-slate-600">Order Reference: <strong className="text-slate-900 font-mono">{paymentInfo.order_ref}</strong></p>
                <p className="text-brand-700 font-bold text-sm mt-1">Amount: ₹{paymentInfo.price}</p>
              </div>
            </div>

            {/* UTR Submission Form */}
            <div>
              {request.status === 'payment_submitted' ? (
                <div className="p-5 bg-amber-50 border border-amber-200 rounded-xl text-center space-y-3">
                  <Clock className="w-8 h-8 text-amber-600 mx-auto" />
                  <h3 className="text-sm font-bold text-amber-900">UTR Submitted — Verification Pending</h3>
                  <p className="text-xs text-amber-800">
                    Your 12-digit UTR is being reconciled against our merchant statements. Once confirmed, your full PDF and DOCX will unlock immediately.
                  </p>
                </div>
              ) : (
                <form onSubmit={handlePaymentSubmit} className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                      12-Digit UPI Transaction Reference (UTR) *
                    </label>
                    <input
                      type="text"
                      maxLength={12}
                      value={utr}
                      onChange={(e) => setUtr(e.target.value)}
                      placeholder="e.g. 432109876543"
                      className="w-full text-sm font-mono bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                    />
                    <p className="text-[10px] text-slate-400 mt-1">Found in your payment receipt from PhonePe, GPay, Paytm, or BHIM.</p>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                      Payment Screenshot (Optional)
                    </label>
                    <input
                      type="file"
                      accept="image/*,.pdf"
                      onChange={(e) => setScreenshotFile(e.target.files[0])}
                      className="w-full text-xs text-slate-500 file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-slate-100 file:text-slate-700 hover:file:bg-slate-200"
                    />
                  </div>

                  {paymentError && <p className="text-xs text-red-500 font-semibold">{paymentError}</p>}

                  <button
                    type="submit"
                    disabled={actionLoading}
                    className="w-full py-3 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-xl shadow-sm transition disabled:opacity-50"
                  >
                    {actionLoading ? 'Submitting UTR...' : 'Confirm & Submit UTR'}
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      )}

      {/* SECTION 2: UNLOCKED DELIVERABLES (When Paid or Delivered) */}
      {['paid', 'delivered'].includes(request.status) && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 sm:p-8 space-y-4 shadow-sm">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 bg-emerald-100 rounded-xl text-emerald-800">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-emerald-900">Payment Verified — Full Deliverables Unlocked</h2>
              <p className="text-xs text-emerald-700">
                Your edited research manuscript is available below. Download links are securely signed and valid on demand.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
            {deliverables.length > 0 ? (
              deliverables.map((deliv) => (
                <a
                  key={deliv.file_id}
                  href={resolveApiUrl(deliv.download_url)}
                  className="flex items-center justify-between p-4 bg-white rounded-xl border border-emerald-300 hover:border-emerald-500 shadow-sm transition group"
                >
                  <div className="flex items-center space-x-3">
                    <FileText className="w-5 h-5 text-emerald-600" />
                    <div>
                      <p className="text-xs font-bold text-slate-800 group-hover:text-emerald-700 transition">{deliv.filename}</p>
                      <p className="text-[10px] text-slate-400 capitalize">{deliv.file_kind.replace('_', ' ')}</p>
                    </div>
                  </div>
                  <Download className="w-4 h-4 text-slate-400 group-hover:text-emerald-600 transition" />
                </a>
              ))
            ) : (
              <p className="text-xs text-slate-500 col-span-2">Generating download tokens...</p>
            )}
          </div>
        </div>
      )}

      {/* SECTION 3: EDITORIAL COMMENTS & DOUBLE-BLIND DISCUSSION */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <h2 className="text-base font-bold text-slate-900 flex items-center space-x-2">
            <MessageSquare className="w-4 h-4 text-brand-600" />
            <span>Editorial Review Thread</span>
          </h2>
          <span className="text-xs text-slate-400">Strict Anonymous Editorial Protection</span>
        </div>

        <div className="space-y-4 max-h-96 overflow-y-auto pr-1">
          {comments.length === 0 ? (
            <p className="text-xs text-slate-400 text-center py-6">No reviewer comments yet. Post questions or instructions below.</p>
          ) : (
            comments.map((c) => (
              <div
                key={c.id}
                className={`p-3.5 rounded-xl text-xs ${
                  c.is_staff 
                    ? 'bg-purple-50 border border-purple-200 ml-6' 
                    : 'bg-slate-50 border border-slate-200 mr-6'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className={`font-bold ${c.is_staff ? 'text-purple-800' : 'text-slate-800'}`}>
                    {c.author_name}
                  </span>
                  <span className="text-[10px] text-slate-400">{new Date(c.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                </div>
                <p className="text-slate-700 leading-relaxed whitespace-pre-wrap">{c.message}</p>
              </div>
            ))
          )}
        </div>

        <form onSubmit={handleCommentSubmit} className="flex gap-2">
          <input
            type="text"
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            placeholder="Type a message to the Marginly academic team..."
            className="flex-1 text-xs bg-slate-50 border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
          <button
            type="submit"
            className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition"
          >
            <Send className="w-3.5 h-3.5" />
            <span>Send</span>
          </button>
        </form>
      </div>
    </div>
  );
};

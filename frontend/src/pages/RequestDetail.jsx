import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { requestsApi } from '../api/requests';
import { paymentsApi } from '../api/payments';
import { resolveApiUrl } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { getApiErrorInfo } from '../lib/authErrors';
import { MultiFileUploader } from '../components/MultiFileUploader';
import { PdfPreviewModal } from '../components/PdfPreviewModal';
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

  // Payment state (Razorpay only)
  const [paymentError, setPaymentError] = useState('');
  const [receipt, setReceipt] = useState(null);
  const [customerFiles, setCustomerFiles] = useState([]);
  const [extraFileItems, setExtraFileItems] = useState([]);
  const [uploadingExtra, setUploadingExtra] = useState(false);
  const [pdfModal, setPdfModal] = useState({ open: false, title: '', viewUrl: '', downloadUrl: '' });

  const fetchDetails = useCallback(async () => {
    try {
      const [data, commData, filesData] = await Promise.all([
        requestsApi.getRequestDetail(id),
        requestsApi.getComments(id),
        requestsApi.listFiles(id).catch(() => []),
      ]);
      setRequest(data);
      setComments(commData);
      setCustomerFiles(Array.isArray(filesData) ? filesData : []);

      const sideTasks = [];
      if (['ready', 'payment_submitted', 'paid', 'delivered', 'completed'].includes(data.status)) {
        sideTasks.push(
          paymentsApi
            .getPaymentInfo(id)
            .then((pInfo) => setPaymentInfo(pInfo))
            .catch((e) => console.warn('Could not fetch payment info:', e))
        );
      }
      if (['paid', 'delivered', 'completed'].includes(data.status)) {
        sideTasks.push(
          requestsApi
            .getDeliverables(id)
            .then((delivData) => setDeliverables(delivData.deliverables || []))
            .catch((e) => console.warn('Could not fetch deliverables:', e))
        );
      }
      if (sideTasks.length > 0) {
        await Promise.all(sideTasks);
      }
    } catch (err) {
      setError(getApiErrorInfo(err, 'Failed to load request details.').message);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchDetails();
  }, [fetchDetails]);

  // Controlled 20s visibility-aware polling while payment verification is pending
  useEffect(() => {
    if (request?.status !== 'payment_submitted') return undefined;
    const idTimer = setInterval(() => {
      if (typeof document !== 'undefined' && document.visibilityState === 'visible') {
        fetchDetails();
      }
    }, 20000);
    return () => clearInterval(idTimer);
  }, [request?.status, fetchDetails]);

  useEffect(() => {
    const isActive = request && !['delivered', 'rejected'].includes(request.status);
    const onFocus = () => {
      if (!document.hidden) fetchDetails();
    };
    window.addEventListener('focus', onFocus);
    let timer = null;
    if (isActive) {
      timer = setInterval(() => {
        if (!document.hidden) fetchDetails();
      }, 20000);
    }
    return () => {
      window.removeEventListener('focus', onFocus);
      if (timer) clearInterval(timer);
    };
  }, [request?.status, fetchDetails]);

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

  const handleRazorpayCheckout = async () => {
    setPaymentError('');
    setActionLoading(true);
    try {
      const order = await paymentsApi.createRazorpayOrder(id);
      if (typeof window === 'undefined' || !window.Razorpay) {
        setPaymentError('Razorpay checkout script failed to load. Please refresh and try again.');
        setActionLoading(false);
        return;
      }

      const keyId = import.meta.env.VITE_RAZORPAY_KEY_ID || order.key_id;
      const rzp = new window.Razorpay({
        key: keyId,
        amount: order.amount,
        currency: order.currency,
        name: 'Marginly',
        description: `Editorial Service (${order.order_ref})`,
        order_id: order.order_id,
        prefill: {
          name: user?.name || '',
          email: user?.email || '',
        },
        theme: { color: '#0284c7' },
        handler: async (response) => {
          try {
            await paymentsApi.verifyRazorpayPayment({
              request_id: Number(id),
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_order_id: response.razorpay_order_id,
              razorpay_signature: response.razorpay_signature,
            });
            setSuccessMsg('Payment verified via Razorpay! Your final deliverables are now unlocked.');
            fetchDetails();
          } catch (err) {
            setPaymentError(err.response?.data?.detail || 'Payment verification failed.');
          } finally {
            setActionLoading(false);
          }
        },
        modal: {
          ondismiss: () => {
            setActionLoading(false);
            setPaymentError('Payment window closed before completion. You can retry or pay via Manual UPI.');
          },
        },
      });
      rzp.on('payment.failed', (resp) => {
        setActionLoading(false);
        setPaymentError(resp?.error?.description || 'Razorpay payment failed. Please try again.');
      });
      rzp.open();
    } catch (err) {
      setPaymentError(err.response?.data?.detail || 'Unable to initiate Razorpay checkout.');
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

          {/* Customer Payment Tracker & Ledger History */}
          <div className="mt-6 pt-5 border-t border-slate-100 space-y-3">
            <div className="grid grid-cols-2 sm:grid-cols-6 gap-2.5 text-xs">
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-[10px] uppercase text-slate-400 font-bold block">Total Fee</span>
                <strong className="text-slate-900">₹{paymentInfo.total_fee ?? paymentInfo.price}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-[10px] uppercase text-slate-400 font-bold block">Discounts</span>
                <strong className="text-slate-900">₹{paymentInfo.discount_amount ?? 0}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-[10px] uppercase text-slate-400 font-bold block">Final Payable</span>
                <strong className="text-slate-900">₹{paymentInfo.payable_amount ?? paymentInfo.price}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200">
                <span className="text-[10px] uppercase text-emerald-700 font-bold block">Verified Paid</span>
                <strong className="text-emerald-900">₹{paymentInfo.verified_amount ?? 0}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-amber-50 border border-amber-200">
                <span className="text-[10px] uppercase text-amber-700 font-bold block">Pending Claims</span>
                <strong className="text-amber-900">₹{paymentInfo.pending_amount ?? 0}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-indigo-50 border border-indigo-200">
                <span className="text-[10px] uppercase text-indigo-700 font-bold block">Outstanding</span>
                <strong className="text-indigo-900">₹{paymentInfo.outstanding_balance ?? paymentInfo.price}</strong>
              </div>
            </div>

            {paymentInfo.transactions?.length > 0 && (
              <div className="space-y-1.5">
                <p className="text-[11px] font-bold uppercase text-slate-500 tracking-wider">Payment History</p>
                <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
                  {paymentInfo.transactions.map((t) => (
                    <div key={t.id} className="px-3 py-2 bg-slate-50/60 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <span className="font-mono font-bold text-slate-800">UTR {t.utr}</span>
                      <span className="text-slate-600">Claimed ₹{t.claimed_amount} • Verified ₹{t.received_amount}</span>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-200 text-slate-800">{t.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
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

      {/* SECTION 1: RAZORPAY PAYMENT & WATERMARKED PREVIEW (When Ready) */}
      {['ready', 'payment_submitted'].includes(request.status) && paymentInfo && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900 flex items-center space-x-2">
                <CreditCard className="w-5 h-5 text-brand-600" />
                <span>Editorial Work Ready — Secure Razorpay Checkout</span>
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Complete your payment via Razorpay (UPI, Cards, NetBanking) to unlock full PDF and DOCX deliverables immediately.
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

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
            <div className="bg-slate-50 p-5 rounded-xl border border-slate-200 space-y-2.5 text-xs">
              <p className="text-[11px] font-bold uppercase text-slate-500 tracking-wider">Order &amp; Fee Summary</p>
              <div className="flex justify-between">
                <span className="text-slate-500">Manuscript Title</span>
                <strong className="text-slate-900 text-right max-w-[60%] truncate">{paymentInfo.title || request.title}</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Request ID</span>
                <strong className="font-mono text-slate-900">#{request.id} ({paymentInfo.order_ref})</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Service Type</span>
                <strong className="uppercase text-slate-900">{(paymentInfo.service_type || request.service_type).replace('_', ' ')}</strong>
              </div>
              <div className="flex justify-between border-t border-slate-200 pt-2">
                <span className="text-slate-500">Original Quotation</span>
                <strong className="text-slate-900">₹{paymentInfo.original_quotation ?? paymentInfo.price}</strong>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Discount</span>
                <strong className="text-slate-900">-₹{paymentInfo.discount_amount ?? 0}</strong>
              </div>
              {paymentInfo.verified_amount > 0 && (
                <div className="flex justify-between">
                  <span className="text-emerald-700">Previously Verified</span>
                  <strong className="text-emerald-700">₹{paymentInfo.verified_amount}</strong>
                </div>
              )}
              <div className="flex justify-between border-t border-slate-200 pt-2 text-sm">
                <span className="font-bold text-slate-900">Total Payable Amount</span>
                <strong className="text-brand-700">₹{paymentInfo.outstanding_balance ?? paymentInfo.price}</strong>
              </div>
            </div>

            <div className="space-y-4">
              {!paymentInfo.razorpay_configured ? (
                <div role="alert" className="p-5 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900 space-y-1">
                  <p className="font-bold">Payment Temporarily Unavailable</p>
                  <p>Online Razorpay checkout is currently not configured. Please contact support.</p>
                </div>
              ) : (
                <div className="p-5 rounded-xl bg-brand-50/70 border border-brand-200 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-900">Razorpay Standard Checkout</span>
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-brand-100 text-brand-800">
                      {paymentInfo.razorpay_mode === 'live' ? 'Live' : 'Test Mode'}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600">
                    Pay ₹{paymentInfo.outstanding_balance ?? paymentInfo.price} securely via UPI, Credit/Debit Cards, or NetBanking. Deliverables unlock automatically upon verification.
                  </p>
                  <button
                    type="button"
                    onClick={handleRazorpayCheckout}
                    disabled={actionLoading}
                    className="w-full py-3 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl shadow-sm transition disabled:opacity-50"
                  >
                    {actionLoading ? 'Opening Razorpay Checkout...' : `Pay Securely ₹${paymentInfo.outstanding_balance ?? paymentInfo.price}`}
                  </button>
                  {paymentInfo.razorpay_order_id && (
                    <button
                      type="button"
                      disabled={actionLoading}
                      onClick={async () => {
                        setActionLoading(true);
                        setPaymentError('');
                        try {
                          await paymentsApi.checkRazorpayStatus(id);
                          await fetchDetails();
                        } catch (err) {
                          setPaymentError(err.response?.data?.detail || 'Could not refresh payment status.');
                        } finally {
                          setActionLoading(false);
                        }
                      }}
                      className="w-full py-2 bg-white hover:bg-slate-50 border border-slate-300 text-slate-700 font-semibold text-xs rounded-xl transition"
                    >
                      Check Payment Status
                    </button>
                  )}
                  {paymentError && <p role="alert" className="text-xs text-red-600 font-semibold">{paymentError}</p>}
                </div>
              )}
            </div>
          </div>

          {/* Customer Payment Tracker & Ledger History */}
          <div className="mt-4 pt-4 border-t border-slate-100 space-y-3">
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-xs">
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-[10px] uppercase text-slate-400 font-bold block">Original Quote</span>
                <strong className="text-slate-900">₹{paymentInfo.original_quotation ?? paymentInfo.price}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-[10px] uppercase text-slate-400 font-bold block">Discount</span>
                <strong className="text-slate-900">₹{paymentInfo.discount_amount ?? 0}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-[10px] uppercase text-slate-400 font-bold block">Final Payable</span>
                <strong className="text-slate-900">₹{paymentInfo.payable_amount ?? paymentInfo.price}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200">
                <span className="text-[10px] uppercase text-emerald-700 font-bold block">Verified Paid</span>
                <strong className="text-emerald-900">₹{paymentInfo.verified_amount ?? 0}</strong>
              </div>
              <div className="p-2.5 rounded-lg bg-indigo-50 border border-indigo-200">
                <span className="text-[10px] uppercase text-indigo-700 font-bold block">Outstanding</span>
                <strong className="text-indigo-900">₹{paymentInfo.outstanding_balance ?? paymentInfo.price}</strong>
              </div>
            </div>

            {paymentInfo.transactions?.length > 0 && (
              <div className="space-y-1.5">
                <p className="text-[11px] font-bold uppercase text-slate-500 tracking-wider">Payment History</p>
                <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
                  {paymentInfo.transactions.map((t) => (
                    <div key={t.id} className="px-3 py-2 bg-slate-50/60 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <span className="font-mono font-bold text-slate-800">{t.bank_reference || t.utr}</span>
                      <span className="text-slate-600">Verified ₹{t.received_amount}</span>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-200 text-slate-800">{t.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* SECTION 2: UNLOCKED DELIVERABLES (When Paid, Delivered, or Completed) */}
      {['paid', 'delivered', 'completed'].includes(request.status) && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 sm:p-8 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center space-x-3">
              <div className="p-2.5 bg-emerald-100 rounded-xl text-emerald-800">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-emerald-950">Payment Verified — Deliverables Unlocked</h2>
              </div>
            </div>
            <button
              type="button"
              onClick={async () => {
                try {
                  const r = await paymentsApi.getPaymentReceipt(id);
                  const text = [
                    `MARGINLY PAYMENT RECEIPT`,
                    `Receipt Number: ${r.receipt_number}`,
                    `Order Reference: ${r.order_ref}`,
                    `Manuscript: ${r.manuscript_title} (#${r.request_id})`,
                    `Customer: ${r.customer_name || ''} (${r.customer_email || ''})`,
                    `Amount Paid: INR ${r.amount_paid_inr}`,
                    `Provider: ${r.payment_provider} (${r.payment_environment})`,
                    `Razorpay Payment ID: ${r.razorpay_payment_id || 'N/A'}`,
                    `Razorpay Order ID: ${r.razorpay_order_id || 'N/A'}`,
                    `Paid At: ${r.paid_at}`,
                  ].join('\n');
                  const blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement('a');
                  a.href = url;
                  a.download = `${r.receipt_number || 'receipt'}.txt`;
                  a.click();
                  URL.revokeObjectURL(url);
                } catch {
                  setError('Unable to download payment receipt.');
                }
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-emerald-300 text-emerald-800 rounded-lg text-xs font-bold hover:bg-emerald-100"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download Receipt</span>
            </button>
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

      {/* SECTION 2B: UPLOADED RESEARCH DOCUMENTS & ADDITIONAL MATERIALS */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <h2 className="text-base font-bold text-slate-900 flex items-center space-x-2">
            <FileText className="w-4 h-4 text-brand-600" />
            <span>Uploaded Research Documents ({customerFiles.length})</span>
          </h2>
          <span className="text-xs text-slate-500">
            {request.status === 'submitted'
              ? 'You can add or remove files before editorial work begins.'
              : 'Original files are locked; you may still upload additional supporting documents.'}
          </span>
        </div>

        {customerFiles.length === 0 ? (
          <p className="text-xs text-slate-400 italic">No customer documents uploaded yet.</p>
        ) : (
          <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden">
            {customerFiles.map((f) => (
              <div key={f.id} className="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs bg-slate-50/40">
                <div>
                  <p className="font-semibold text-slate-900">{f.filename}</p>
                  <p className="text-[11px] text-slate-500">
                    {f.document_category.replace(/_/g, ' ')} • {(f.size_bytes / 1024).toFixed(1)} KB • v{f.version_number}
                  </p>
                  {f.instructions && <p className="text-[11px] text-slate-600 italic mt-0.5">{f.instructions}</p>}
                </div>
                <div className="flex items-center gap-2">
                  {f.view_url && (
                    <button
                      type="button"
                      onClick={() =>
                        setPdfModal({
                          open: true,
                          title: f.filename,
                          viewUrl: f.view_url,
                          downloadUrl: resolveApiUrl(f.download_url),
                        })
                      }
                      className="inline-flex items-center gap-1 px-2.5 py-1 bg-indigo-50 text-indigo-700 rounded-lg font-semibold"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      <span>Preview</span>
                    </button>
                  )}
                  <a
                    href={resolveApiUrl(f.download_url)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 bg-slate-100 text-slate-700 rounded-lg font-semibold"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>Download</span>
                  </a>
                  {request.status === 'submitted' && (
                    <button
                      type="button"
                      onClick={async () => {
                        try {
                          await requestsApi.deleteFile(id, f.id);
                          fetchDetails();
                        } catch (err) {
                          setError(err.response?.data?.detail || 'Cannot remove file.');
                        }
                      }}
                      className="px-2 py-1 text-red-600 hover:bg-red-50 rounded font-semibold"
                    >
                      Remove
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {!['rejected', 'cancelled', 'completed'].includes(request.status) && (
          <div className="pt-2 space-y-3">
            <p className="text-xs font-semibold text-slate-700">Upload Additional Supporting Documents</p>
            <MultiFileUploader
              items={extraFileItems}
              setItems={setExtraFileItems}
              disabled={uploadingExtra}
            />
            {extraFileItems.some((it) => it.status !== 'uploaded') && (
              <button
                type="button"
                disabled={uploadingExtra}
                onClick={async () => {
                  setUploadingExtra(true);
                  setError('');
                  try {
                    for (const it of extraFileItems) {
                      if (it.status === 'uploaded') continue;
                      const fd = new FormData();
                      fd.append('file', it.file);
                      fd.append('document_category', it.category);
                      if (it.instructions?.trim()) fd.append('instructions', it.instructions.trim());
                      await requestsApi.uploadFiles(id, fd);
                    }
                    setExtraFileItems([]);
                    setSuccessMsg('Additional supporting documents uploaded.');
                    fetchDetails();
                  } catch (err) {
                    setError(err.response?.data?.detail || 'Failed to upload additional document.');
                  } finally {
                    setUploadingExtra(false);
                  }
                }}
                className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white rounded-lg text-xs font-bold disabled:opacity-50"
              >
                {uploadingExtra ? 'Uploading...' : 'Upload Additional Documents'}
              </button>
            )}
          </div>
        )}
      </div>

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

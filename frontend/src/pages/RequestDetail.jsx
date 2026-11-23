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
  ShieldCheck
} from 'lucide-react';

export const RequestDetail = () => {
  const { id } = useParams();
  const { user } = useAuth();
  const [request, setRequest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [paying, setPaying] = useState(false);
  const [error, setError] = useState('');
  const [successPaymentMsg, setSuccessPaymentMsg] = useState('');

  const fetchDetails = async () => {
    try {
      const data = await requestsApi.getRequestById(id);
      setRequest(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load request details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDetails();
  }, [id]);

  const loadRazorpayScript = () => {
    return new Promise((resolve) => {
      if (window.Razorpay) {
        resolve(true);
        return;
      }
      const script = document.createElement('script');
      script.src = 'https://checkout.razorpay.com/v1/checkout.js';
      script.onload = () => resolve(true);
      script.onerror = () => resolve(false);
      document.body.appendChild(script);
    });
  };

  const handlePayment = async () => {
    setPaying(true);
    setError('');
    setSuccessPaymentMsg('');
    try {
      // 1. Create order on backend
      const orderData = await paymentsApi.createOrder(request.id);

      // Check if Razorpay script is accessible
      const scriptLoaded = await loadRazorpayScript();

      if (scriptLoaded && window.Razorpay && !orderData.key_id.startsWith('rzp_test_placeholder')) {
        // Open live Razorpay Checkout modal
        const options = {
          key: orderData.key_id,
          amount: Math.round(orderData.amount * 100),
          currency: orderData.currency,
          name: 'ScholarDesk',
          description: `Editorial Review Fee for Request #${orderData.request_id}`,
          order_id: orderData.order_id,
          prefill: {
            name: user?.name,
            email: request.contact_email,
          },
          theme: {
            color: '#0284c7',
          },
          handler: async (response) => {
            try {
              await paymentsApi.verifyPayment({
                request_id: request.id,
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              });
              setSuccessPaymentMsg('Payment of ₹' + orderData.amount.toLocaleString() + ' verified! Status updated to PAID.');
              await fetchDetails();
            } catch (vErr) {
              setError('Payment verification failed: ' + (vErr.response?.data?.detail || vErr.message));
            }
          },
          modal: {
            ondismiss: () => {
              setPaying(false);
            }
          }
        };
        const rzp = new window.Razorpay(options);
        rzp.open();
      } else {
        // Simulated Dev Mode Checkout (automatic HMAC-verified test transaction)
        const simPaymentId = `pay_${Date.now().toString(36)}`;
        await paymentsApi.verifyPayment({
          request_id: request.id,
          razorpay_order_id: orderData.order_id,
          razorpay_payment_id: simPaymentId,
          razorpay_signature: 'simulated_signature_valid',
        });
        setSuccessPaymentMsg(`Simulated Payment of ₹${orderData.amount.toLocaleString()} confirmed (Order: ${orderData.order_id}). Status advanced to PAID!`);
        await fetchDetails();
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to initiate payment.');
    } finally {
      setPaying(false);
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

        {/* Action Prompt when Price is Set (Razorpay Trigger) */}
        {request.status === 'price_set' && (
          <div className="mt-6 p-5 bg-purple-50 border-2 border-purple-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h4 className="text-sm font-bold text-purple-900 flex items-center space-x-1.5">
                <CreditCard className="w-4 h-4 text-purple-700" />
                <span>Editorial Quote Finalized — Ready for Payment</span>
              </h4>
              <p className="text-xs text-purple-700 mt-1">
                Our academic reviewers have reviewed and accepted your submission. Complete payment of ₹{request.price?.toLocaleString()} INR via secure Razorpay checkout to immediately start editing.
              </p>
            </div>
            <button
              id="pay-now-btn"
              onClick={handlePayment}
              disabled={paying}
              className="px-6 py-3 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white font-bold rounded-xl text-sm transition shadow-md flex items-center justify-center space-x-2 flex-shrink-0"
            >
              {paying ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Processing...</span>
                </>
              ) : (
                <>
                  <ShieldCheck className="w-4 h-4" />
                  <span>Pay ₹{request.price?.toLocaleString()}</span>
                </>
              )}
            </button>
          </div>
        )}

        {/* Confirmation banner if paid */}
        {['paid', 'in_progress'].includes(request.status) && (
          <div className="mt-6 p-4 bg-indigo-50 border border-indigo-200 rounded-xl flex items-center space-x-3 text-indigo-900">
            <CheckCircle2 className="w-5 h-5 text-indigo-600 flex-shrink-0" />
            <div className="text-xs">
              <span className="font-bold">Editorial Fee Confirmed (₹{request.price?.toLocaleString()})</span>
              <p className="text-indigo-700 mt-0.5">Your manuscript is currently undergoing editorial review and formatting.</p>
            </div>
          </div>
        )}
      </div>

      {/* Completed Deliverables Banner (If Delivered) */}
      {deliveryFiles.length > 0 && (
        <div className="bg-emerald-50 border-2 border-emerald-300 rounded-2xl p-6 shadow-sm mb-8">
          <div className="flex items-center space-x-2 text-emerald-800 mb-3">
            <PackageCheck className="w-6 h-6 text-emerald-600" />
            <h3 className="text-base font-bold">Editorial Deliverables Ready for Download</h3>
          </div>
          <p className="text-xs text-emerald-700 mb-4">
            The editorial review team has completed proofreading, layout formatting, and structural checks.
          </p>
          <div className="space-y-2">
            {deliveryFiles.map((file) => (
              <div key={file.id} className="bg-white p-3.5 rounded-xl border border-emerald-200 flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <FileText className="w-5 h-5 text-emerald-600" />
                  <div>
                    <p className="text-xs font-bold text-slate-800">{file.original_filename}</p>
                    <span className="text-[10px] text-slate-400">Delivered {new Date(file.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <a
                  href={`http://localhost:8000${file.file_url}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  download
                  className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-lg transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Deliverable</span>
                </a>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Two Column Layout: Details & Files on Left, Comment Thread on Right */}
      <div className="grid lg:grid-cols-5 gap-8">
        <div className="lg:col-span-3 space-y-6">
          {/* Metadata Card */}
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
              Attached Files ({userFiles.length})
            </h3>

            {userFiles.length === 0 ? (
              <p className="text-xs text-slate-400 py-4 text-center">No manuscript drafts attached yet.</p>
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
                    <a
                      href={`http://localhost:8000${file.file_url}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      download
                      className="p-2 text-slate-500 hover:text-brand-600 transition"
                      title="Download File"
                    >
                      <Download className="w-4 h-4" />
                    </a>
                  </div>
                ))}
              </div>
            )}

            {/* File uploader for additional files */}
            <FileUploader
              requestId={request.id}
              onUploadSuccess={fetchDetails}
              allowedKinds={['draft', 'photo', 'result', 'other']}
            />
          </div>
        </div>

        {/* Right column: Anonymized Discussion Thread */}
        <div className="lg:col-span-2">
          <CommentThread
            requestId={request.id}
            comments={request.comments}
            onCommentAdded={fetchDetails}
          />
        </div>
      </div>
    </div>
  );
};

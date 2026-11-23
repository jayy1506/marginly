import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { requestsApi } from '../api/requests';
import { adminApi } from '../api/admin';
import { CommentThread } from '../components/CommentThread';
import {
  Shield,
  ArrowLeft,
  CheckCircle2,
  XCircle,
  FileText,
  Download,
  UploadCloud,
  Loader2,
  AlertCircle,
  Clock,
  Layers,
  Building,
  Calendar,
  Send
} from 'lucide-react';

export const AdminRequestDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [request, setRequest] = useState(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Form states
  const [customPrice, setCustomPrice] = useState('');
  const [rejectionReason, setRejectionReason] = useState('');
  const [showRejectModal, setShowRejectModal] = useState(false);
  const [deliveryFile, setDeliveryFile] = useState(null);
  const [uploadingDelivery, setUploadingDelivery] = useState(false);

  const fetchRequest = async () => {
    try {
      const data = await requestsApi.getRequestById(id);
      setRequest(data);
      if (data.price) setCustomPrice(data.price.toString());
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load request details');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRequest();
  }, [id]);

  const handleStatusChange = async (newStatus, extra = {}) => {
    setUpdating(true);
    setError('');
    setSuccessMsg('');
    try {
      const payload = { status: newStatus, ...extra };
      const updated = await adminApi.updateRequest(id, payload);
      setRequest(updated);
      setSuccessMsg(`Status updated to "${newStatus.replace('_', ' ').toUpperCase()}" successfully.`);
      setShowRejectModal(false);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update request');
    } finally {
      setUpdating(false);
    }
  };

  const handlePriceSet = async (e) => {
    e.preventDefault();
    const priceNum = parseFloat(customPrice);
    if (isNaN(priceNum) || priceNum <= 0) {
      setError('Please enter a valid price quote greater than 0.');
      return;
    }
    setUpdating(true);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await adminApi.updateRequest(id, { price: priceNum, status: 'price_set' });
      setRequest(updated);
      setSuccessMsg(`Fee quote of ₹${priceNum.toLocaleString()} set and email notification sent to author!`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to set price');
    } finally {
      setUpdating(false);
    }
  };

  const handleDeliveryUpload = async (e) => {
    e.preventDefault();
    if (!deliveryFile) {
      setError('Please select a deliverable file to upload.');
      return;
    }
    setUploadingDelivery(true);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await adminApi.uploadDelivery(id, deliveryFile);
      setRequest(updated);
      setDeliveryFile(null);
      setSuccessMsg('Delivery file uploaded and manuscript marked as DELIVERED!');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload delivery package');
    } finally {
      setUploadingDelivery(false);
    }
  };

  if (loading) {
    return (
      <div className="py-24 text-center">
        <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-brand-600 mx-auto"></div>
        <p className="text-xs text-slate-500 mt-3">Loading administrative file...</p>
      </div>
    );
  }

  if (error && !request) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
        <h2 className="text-base font-bold text-slate-800">{error}</h2>
        <Link to="/admin" className="text-xs font-semibold text-brand-600 mt-4 inline-block">&larr; Back to Queue</Link>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 sm:px-6">
      {/* Breadcrumb */}
      <div className="mb-6 flex items-center justify-between">
        <Link to="/admin" className="inline-flex items-center space-x-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 transition">
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Request Queue</span>
        </Link>
        <span className="text-xs bg-purple-100 text-purple-800 font-semibold px-2.5 py-1 rounded-full flex items-center space-x-1">
          <Shield className="w-3.5 h-3.5" />
          <span>Anonymous Reviewer Workspace</span>
        </span>
      </div>

      {successMsg && (
        <div className="mb-6 p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs font-medium flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {error && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-800 rounded-xl text-xs font-medium flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Main card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm mb-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-100">
          <div>
            <div className="flex items-center space-x-2 mb-1.5">
              <span className="text-xs font-bold uppercase tracking-wider text-purple-700 bg-purple-50 px-2 py-0.5 rounded border border-purple-200">
                {request.service_type}
              </span>
              <span className="text-xs text-slate-400">Request #{request.id}</span>
              <span className="text-xs font-bold uppercase text-slate-700 bg-slate-100 px-2 py-0.5 rounded">
                Status: {request.status.replace('_', ' ')}
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold text-slate-900 leading-tight">{request.title}</h1>
            <p className="text-xs text-slate-500 mt-1">Author: {request.contact_email} {request.co_authors && `• Co-Authors: ${request.co_authors}`}</p>
          </div>

          <div className="text-left md:text-right p-4 bg-slate-50 rounded-xl border border-slate-200/80">
            <span className="text-[11px] font-semibold text-slate-400 uppercase block">Current Quoted Fee</span>
            <p className="text-2xl font-black text-slate-900">
              {request.price ? `₹${request.price.toLocaleString()}` : 'Unset'}
            </p>
          </div>
        </div>

        {/* Admin Action Controls */}
        <div className="pt-6">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">Editorial Decision Actions</h3>
          <div className="flex flex-wrap gap-2.5">
            {request.status === 'submitted' && (
              <>
                <button
                  onClick={() => handleStatusChange('accepted')}
                  disabled={updating}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs rounded-lg transition shadow-sm flex items-center space-x-1.5"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Accept Submission</span>
                </button>
                <button
                  onClick={() => setShowRejectModal(true)}
                  disabled={updating}
                  className="px-4 py-2 bg-red-50 hover:bg-red-100 text-red-700 font-semibold text-xs rounded-lg border border-red-200 transition flex items-center space-x-1.5"
                >
                  <XCircle className="w-4 h-4" />
                  <span>Reject Submission</span>
                </button>
              </>
            )}

            {/* Quick status progress buttons */}
            {request.status === 'paid' && (
              <button
                onClick={() => handleStatusChange('in_progress')}
                disabled={updating}
                className="px-4 py-2 bg-cyan-600 hover:bg-cyan-700 text-white font-semibold text-xs rounded-lg transition"
              >
                Start Review (Mark In Progress)
              </button>
            )}

            {request.status === 'delivered' && (
              <button
                onClick={() => handleStatusChange('completed')}
                disabled={updating}
                className="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white font-semibold text-xs rounded-lg transition"
              >
                Mark Complete
              </button>
            )}
          </div>

          {/* Pricing Panel for Thesis & Project */}
          <div className="mt-6 pt-6 border-t border-slate-100">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-600 mb-2">
              Fee Assessment & Quote Setting (INR)
            </h4>
            <form onSubmit={handlePriceSet} className="flex flex-wrap items-center gap-3">
              <div className="relative">
                <span className="absolute left-3 top-2.5 text-xs font-bold text-slate-400">₹</span>
                <input
                  type="number"
                  min="1"
                  step="50"
                  value={customPrice}
                  onChange={(e) => setCustomPrice(e.target.value)}
                  placeholder="e.g., 3500"
                  className="pl-7 pr-3 py-2 text-xs font-bold bg-slate-50 border border-slate-300 rounded-lg w-40 focus:outline-none focus:ring-1 focus:ring-purple-500"
                />
              </div>
              <button
                type="submit"
                disabled={updating}
                className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white text-xs font-bold rounded-lg transition shadow-sm"
              >
                {request.price ? 'Update Fee & Notify Author' : 'Set Fee & Move to Price Set'}
              </button>
              <span className="text-[11px] text-slate-400">
                (Saves quote and triggers automated email to {request.contact_email})
              </span>
            </form>
          </div>
        </div>
      </div>

      {/* Rejection Modal */}
      {showRejectModal && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200">
            <h3 className="text-sm font-bold text-slate-900">Confirm Rejection of Manuscript</h3>
            <p className="text-xs text-slate-500 mt-1">Provide feedback or policy reason for the author.</p>
            <textarea
              rows="3"
              value={rejectionReason}
              onChange={(e) => setRejectionReason(e.target.value)}
              placeholder="e.g., Topic outside current reviewer scope, or insufficient primary data..."
              className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-3 mt-3 focus:outline-none focus:ring-1 focus:ring-red-500"
            ></textarea>
            <div className="flex justify-end gap-2 mt-4">
              <button
                onClick={() => setShowRejectModal(false)}
                className="px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
              >
                Cancel
              </button>
              <button
                onClick={() => handleStatusChange('rejected', { rejection_reason: rejectionReason })}
                disabled={updating}
                className="px-4 py-1.5 text-xs font-bold bg-red-600 hover:bg-red-700 text-white rounded-lg transition"
              >
                Confirm Reject
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Delivery Upload Section */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm mb-8">
        <h3 className="text-sm font-bold text-slate-900 mb-1 flex items-center space-x-2">
          <Send className="w-4 h-4 text-emerald-600" />
          <span>Upload Final Editorial Deliverables</span>
        </h3>
        <p className="text-xs text-slate-500 mb-4">
          Upload completed tracked-changes docx, formatted PDF, or comprehensive peer review report. Uploading automatically sets status to <strong>DELIVERED</strong> and notifies the author.
        </p>

        <form onSubmit={handleDeliveryUpload} className="flex flex-col sm:flex-row items-center gap-3">
          <input
            type="file"
            onChange={(e) => setDeliveryFile(e.target.files?.[0] || null)}
            className="text-xs file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-emerald-50 file:text-emerald-700 hover:file:bg-emerald-100"
          />
          <button
            type="submit"
            disabled={uploadingDelivery || !deliveryFile}
            className="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-bold text-xs rounded-lg transition shadow-sm flex items-center space-x-1.5"
          >
            {uploadingDelivery ? <Loader2 className="w-4 h-4 animate-spin" /> : <UploadCloud className="w-4 h-4" />}
            <span>Deliver to Author</span>
          </button>
        </form>
      </div>

      {/* Two Column Layout: Manuscript Details & Files on Left, Comment Thread on Right */}
      <div className="grid lg:grid-cols-5 gap-8">
        <div className="lg:col-span-3 space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-slate-900 pb-2 border-b border-slate-100">
              Submitted Manuscript Metadata
            </h3>
            <div className="grid sm:grid-cols-2 gap-4 text-xs">
              <div>
                <span className="text-slate-400 font-medium">Research Discipline</span>
                <p className="font-semibold text-slate-800 mt-0.5">{request.research_area}</p>
              </div>
              {request.university && (
                <div>
                  <span className="text-slate-400 font-medium">Institution</span>
                  <p className="font-semibold text-slate-800 mt-0.5">{request.university}</p>
                </div>
              )}
              {request.page_count && (
                <div>
                  <span className="text-slate-400 font-medium">Length</span>
                  <p className="font-semibold text-slate-800 mt-0.5">{request.page_count} pages</p>
                </div>
              )}
              {request.deadline && (
                <div>
                  <span className="text-slate-400 font-medium">Author Deadline</span>
                  <p className="font-semibold text-slate-800 mt-0.5">{request.deadline}</p>
                </div>
              )}
            </div>

            {request.requirements && (
              <div className="pt-3 border-t border-slate-100">
                <span className="text-xs text-slate-400 font-medium">Author's Specific Guidelines</span>
                <p className="text-xs text-slate-700 mt-1 bg-slate-50 p-2.5 rounded-lg border border-slate-100">{request.requirements}</p>
              </div>
            )}

            <div className="pt-3 border-t border-slate-100">
              <span className="text-xs text-slate-400 font-medium">Abstract & Instructions</span>
              <p className="text-xs text-slate-700 mt-1 whitespace-pre-wrap leading-relaxed">{request.details}</p>
            </div>
          </div>

          {/* Files List */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 pb-2 border-b border-slate-100 mb-3">
              All Associated Files ({request.files.length})
            </h3>
            {request.files.length === 0 ? (
              <p className="text-xs text-slate-400 py-3 text-center">No files uploaded.</p>
            ) : (
              <div className="space-y-2">
                {request.files.map((file) => (
                  <div key={file.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-200">
                    <div className="flex items-center space-x-3">
                      <FileText className={`w-5 h-5 ${file.kind === 'delivery' ? 'text-emerald-600' : 'text-brand-600'}`} />
                      <div>
                        <p className="text-xs font-semibold text-slate-800">{file.original_filename}</p>
                        <span className="text-[10px] uppercase font-bold text-slate-400">{file.kind}</span>
                      </div>
                    </div>
                    <a
                      href={`http://localhost:8000${file.file_url}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      download
                      className="p-1.5 text-slate-500 hover:text-brand-600 transition"
                    >
                      <Download className="w-4 h-4" />
                    </a>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right column: Anonymous Editorial Comment Thread */}
        <div className="lg:col-span-2">
          <CommentThread
            requestId={request.id}
            comments={request.comments}
            onCommentAdded={fetchRequest}
          />
        </div>
      </div>
    </div>
  );
};

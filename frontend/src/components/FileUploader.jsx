import React, { useState } from 'react';
import { UploadCloud, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { requestsApi } from '../api/requests';

export const FileUploader = ({ requestId, onUploadSuccess, allowedKinds = ['manuscript', 'formatting_guidelines'] }) => {
  const [dragActive, setDragActive] = useState(false);
  const [selectedKind, setSelectedKind] = useState(allowedKinds[0] || 'manuscript');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      await processUpload(e.dataTransfer.files[0]);
    }
  };

  const handleChange = async (e) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      await processUpload(e.target.files[0]);
    }
  };

  const processUpload = async (file) => {
    setError('');
    setSuccessMsg('');

    if (file.size > 20 * 1024 * 1024) {
      setError('File size exceeds the 20MB limit.');
      return;
    }

    setUploading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('kind', selectedKind);
      const uploaded = await requestsApi.uploadFiles(requestId, formData);
      setSuccessMsg(`"${file.name}" uploaded successfully!`);
      if (onUploadSuccess) onUploadSuccess(uploaded);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to upload file. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <div>
          <h4 className="text-sm font-semibold text-slate-800">Upload Research Data or Supporting Files</h4>
          <p className="text-xs text-slate-500">Formats: PDF, DOCX, XLSX, CSV, PNG, JPG (Max 20MB)</p>
        </div>

        <div className="flex items-center space-x-2">
          <label className="text-xs font-medium text-slate-600">Category:</label>
          <select
            value={selectedKind}
            onChange={(e) => setSelectedKind(e.target.value)}
            className="text-xs font-medium bg-slate-50 border border-slate-300 rounded-md px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-brand-500"
          >
            {allowedKinds.map((k) => (
              <option key={k} value={k}>
                {k.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="mb-3 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-xs flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-500" />
          <span>{error}</span>
        </div>
      )}

      {successMsg && (
        <div className="mb-3 p-3 bg-emerald-50 border border-emerald-200 text-emerald-700 rounded-lg text-xs flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-600" />
          <span>{successMsg}</span>
        </div>
      )}

      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition ${
          dragActive
            ? 'border-brand-500 bg-brand-50/50'
            : 'border-slate-300 hover:border-slate-400 bg-slate-50/50'
        }`}
      >
        <input
          type="file"
          id={`file-input-${requestId}`}
          onChange={handleChange}
          disabled={uploading}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
        />

        <div className="flex flex-col items-center justify-center space-y-2 pointer-events-none">
          {uploading ? (
            <>
              <Loader2 className="w-8 h-8 text-brand-600 animate-spin" />
              <p className="text-xs font-medium text-slate-600">Uploading and securing file...</p>
            </>
          ) : (
            <>
              <div className="w-10 h-10 rounded-full bg-brand-100 text-brand-600 flex items-center justify-center">
                <UploadCloud className="w-5 h-5" />
              </div>
              <p className="text-xs font-semibold text-slate-700">
                Drag and drop your file here, or <span className="text-brand-600 underline">browse</span>
              </p>
              <p className="text-[11px] text-slate-400">Attaching as {selectedKind.replace('_', ' ').toUpperCase()}</p>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

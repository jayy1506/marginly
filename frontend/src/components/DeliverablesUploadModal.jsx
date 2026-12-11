import React, { useEffect, useRef, useState } from 'react';
import { UploadCloud, FileText, X, CheckCircle2, AlertCircle, Loader2, RotateCw } from 'lucide-react';
import { adminApi } from '../api/admin';
import { checkBackendReadiness, warmUpBackend } from '../api/client';
import { getApiErrorInfo } from '../lib/authErrors';

const MAX_BYTES = 20 * 1024 * 1024;

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export const DeliverablesUploadModal = ({ open, reqId, onClose, onSuccess }) => {
  const [pdfFile, setPdfFile] = useState(null);
  const [docxFile, setDocxFile] = useState(null);
  const [stage, setStage] = useState('idle'); // idle | validating | uploading | processing | completed | error
  const [uploadPercent, setUploadPercent] = useState(0);
  const [errorMsg, setErrorMsg] = useState('');
  const abortRef = useRef(null);

  useEffect(() => {
    if (open) {
      warmUpBackend();
    }
  }, [open]);

  if (!open) return null;

  const isBusy = stage === 'validating' || stage === 'uploading' || stage === 'processing';

  const validateFile = (file, expectedExt) => {
    if (!file) return `Please select a .${expectedExt} file.`;
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (ext !== expectedExt) {
      return `Invalid file "${file.name}". Expected a .${expectedExt} file.`;
    }
    if (file.size === 0) {
      return `File "${file.name}" is empty.`;
    }
    if (file.size > MAX_BYTES) {
      return `File "${file.name}" (${formatBytes(file.size)}) exceeds the 20 MB limit.`;
    }
    return '';
  };

  const handleSelectFile = (file, ext, setter) => {
    const err = validateFile(file, ext);
    if (err) {
      setErrorMsg(err);
      return;
    }
    setErrorMsg('');
    setter(file);
  };

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    if (isBusy) return;

    setStage('validating');
    setErrorMsg('');
    const pdfErr = validateFile(pdfFile, 'pdf');
    const docxErr = validateFile(docxFile, 'docx');
    if (pdfErr || docxErr) {
      setStage('error');
      setErrorMsg(pdfErr || docxErr);
      return;
    }

    const controller = new AbortController();
    abortRef.current = controller;
    setStage('uploading');
    setUploadPercent(0);

    const attemptUpload = async () => {
      const formData = new FormData();
      formData.append('pdf_file', pdfFile);
      formData.append('docx_file', docxFile);

      await adminApi.uploadDeliverables(reqId, formData, {
        signal: controller.signal,
        onUploadProgress: (evt) => {
          if (evt.total) {
            const pct = Math.min(99, Math.round((evt.loaded / evt.total) * 100));
            setUploadPercent(pct);
            if (pct >= 99) {
              setStage('processing');
            }
          }
        },
      });
    };

    try {
      try {
        await attemptUpload();
      } catch (firstErr) {
        const status = firstErr?.response?.status;
        const isTransient =
          !firstErr?.response && (firstErr?.code === 'ERR_NETWORK' || firstErr?.message === 'Network Error');
        if ((isTransient || status === 502 || status === 503 || status === 504) && !controller.signal.aborted) {
          setStage('validating');
          setUploadPercent(0);
          await checkBackendReadiness({ signal: controller.signal }).catch(() => {});
          setStage('uploading');
          await attemptUpload();
        } else {
          throw firstErr;
        }
      }

      setUploadPercent(100);
      setStage('completed');
      setTimeout(() => {
        setPdfFile(null);
        setDocxFile(null);
        setStage('idle');
        setUploadPercent(0);
        onSuccess();
      }, 600);
    } catch (err) {
      const info = getApiErrorInfo(err, 'Failed to upload deliverables.');
      setStage('error');
      setErrorMsg(info.message);
    } finally {
      abortRef.current = null;
    }
  };

  const handleCancel = () => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
    setStage('idle');
    setUploadPercent(0);
    setErrorMsg('');
    onClose();
  };

  const stageLabel = {
    validating: 'Validating PDF & DOCX files...',
    uploading: `Uploading deliverables (${uploadPercent}%)...`,
    processing: 'Generating watermarked preview & updating manuscript status...',
    completed: 'Deliverables saved & preview ready!',
  }[stage];

  const renderDropZone = (label, ext, file, setter, inputId) => (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-xs font-semibold uppercase text-slate-600 tracking-wider">
        {label} *
      </label>
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          if (!isBusy && e.dataTransfer.files?.[0]) {
            handleSelectFile(e.dataTransfer.files[0], ext, setter);
          }
        }}
        className={`border-2 border-dashed rounded-xl p-3.5 transition ${
          file ? 'border-brand-300 bg-brand-50/40' : 'border-slate-300 hover:border-brand-400 bg-slate-50/60'
        }`}
      >
        {file ? (
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 min-w-0">
              <FileText className="w-4 h-4 text-brand-600 flex-shrink-0" />
              <div className="min-w-0">
                <p className="text-xs font-semibold text-slate-900 truncate">{file.name}</p>
                <p className="text-[11px] text-slate-500">{formatBytes(file.size)}</p>
              </div>
            </div>
            {!isBusy && (
              <button
                type="button"
                onClick={() => setter(null)}
                aria-label={`Remove ${file.name}`}
                className="p-1 text-slate-400 hover:text-red-600 rounded"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>
        ) : (
          <label htmlFor={inputId} className="flex items-center gap-2.5 cursor-pointer text-xs text-slate-600">
            <UploadCloud className="w-4 h-4 text-brand-600 flex-shrink-0" />
            <span>Drop .{ext} here or <span className="text-brand-600 font-semibold">browse</span> (max 20 MB)</span>
          </label>
        )}
        <input
          id={inputId}
          type="file"
          accept={`.${ext}`}
          disabled={isBusy}
          onChange={(e) => e.target.files?.[0] && handleSelectFile(e.target.files[0], ext, setter)}
          className="sr-only"
        />
      </div>
    </div>
  );

  return (
    <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl p-6 max-w-md w-full space-y-4 shadow-xl border border-slate-200">
        <div>
          <h3 className="text-base font-bold text-slate-900">Upload Final Deliverables</h3>
          <p className="text-xs text-slate-500">
            Provide final PDF and DOCX. Page-1 watermarked preview will be generated automatically.
          </p>
        </div>

        {errorMsg && (
          <div role="alert" className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-start justify-between gap-2">
            <div className="flex items-start gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5 text-red-500" />
              <span>{errorMsg}</span>
            </div>
            {pdfFile && docxFile && !isBusy && (
              <button
                type="button"
                onClick={() => handleSubmit()}
                className="inline-flex items-center gap-1 font-semibold px-2 py-1 rounded border border-red-300 hover:bg-red-100 flex-shrink-0"
              >
                <RotateCw className="w-3 h-3" />
                <span>Retry</span>
              </button>
            )}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {renderDropZone('Deliverable PDF', 'pdf', pdfFile, setPdfFile, 'deliverable-pdf-input')}
          {renderDropZone('Deliverable Word (.docx)', 'docx', docxFile, setDocxFile, 'deliverable-docx-input')}

          {(isBusy || stage === 'completed') && (
            <div className="space-y-1.5 bg-slate-50 border border-slate-200 rounded-xl p-3">
              <div className="flex items-center justify-between text-xs font-medium text-slate-700">
                <span className="flex items-center gap-1.5">
                  {stage === 'completed' ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  ) : (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-brand-600" />
                  )}
                  <span>{stageLabel}</span>
                </span>
                {stage === 'uploading' && <span>{uploadPercent}%</span>}
              </div>
              <div className="w-full h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div
                  className={`h-full transition-all duration-200 ${
                    stage === 'processing' ? 'bg-brand-500 animate-pulse w-full' : 'bg-brand-600'
                  }`}
                  style={stage === 'processing' ? undefined : { width: `${uploadPercent}%` }}
                />
              </div>
            </div>
          )}

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={handleCancel}
              className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
            >
              {isBusy ? 'Abort Upload' : 'Cancel'}
            </button>
            <button
              type="submit"
              disabled={isBusy || !pdfFile || !docxFile}
              className="px-4 py-1.5 text-xs font-bold bg-brand-600 text-white rounded-lg hover:bg-brand-700 disabled:opacity-55 disabled:cursor-not-allowed flex items-center gap-1.5"
            >
              {isBusy && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              <span>{isBusy ? 'Processing...' : 'Upload & Generate Preview'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

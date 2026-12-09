import React, { useEffect, useState } from 'react';
import api, { API_TIMEOUTS } from '../api/client';
import { X, ZoomIn, ZoomOut, Maximize2, Minimize2, Download, Loader2, AlertCircle } from 'lucide-react';

export const PdfPreviewModal = ({ open, title, viewUrl, downloadUrl, onClose }) => {
  const [blobUrl, setBlobUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [zoom, setZoom] = useState(100);
  const [fullscreen, setFullscreen] = useState(false);

  useEffect(() => {
    if (!open || !viewUrl) return undefined;
    let revoked = false;
    let createdUrl = null;
    setLoading(true);
    setError('');
    setBlobUrl(null);

    api
      .get(viewUrl.replace(/^\/api\/v1/, ''), {
        responseType: 'blob',
        timeout: API_TIMEOUTS.DOWNLOAD,
      })
      .then((res) => {
        if (revoked) return;
        createdUrl = URL.createObjectURL(res.data);
        setBlobUrl(createdUrl);
      })
      .catch((err) => {
        if (!revoked) {
          setError(err.response?.data?.detail || 'Failed to load PDF preview.');
        }
      })
      .finally(() => {
        if (!revoked) setLoading(false);
      });

    return () => {
      revoked = true;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [open, viewUrl]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 bg-slate-900/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div
        className={`bg-white rounded-2xl shadow-2xl flex flex-col overflow-hidden ${
          fullscreen ? 'w-full h-full' : 'w-full max-w-4xl h-[85vh]'
        }`}
      >
        <div className="px-4 py-3 bg-slate-900 text-white flex items-center justify-between gap-3">
          <h3 className="text-xs sm:text-sm font-bold truncate">{title || 'PDF Preview'}</h3>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(50, z - 25))}
              className="p-1.5 rounded hover:bg-slate-700"
              title="Zoom out"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <span className="text-xs font-mono">{zoom}%</span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(200, z + 25))}
              className="p-1.5 rounded hover:bg-slate-700"
              title="Zoom in"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setFullscreen((f) => !f)}
              className="p-1.5 rounded hover:bg-slate-700"
              title="Toggle fullscreen"
            >
              {fullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
            </button>
            {downloadUrl && (
              <a
                href={downloadUrl}
                className="inline-flex items-center gap-1 px-2.5 py-1 bg-purple-600 hover:bg-purple-700 rounded text-xs font-semibold"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download</span>
              </a>
            )}
            <button type="button" onClick={onClose} className="p-1.5 rounded hover:bg-slate-700" aria-label="Close preview">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
        <div className="flex-1 bg-slate-100 overflow-auto flex items-center justify-center p-2">
          {loading && (
            <div className="text-xs text-slate-500 flex items-center gap-2">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span>Loading secure PDF preview...</span>
            </div>
          )}
          {error && (
            <div role="alert" className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-800 flex items-center gap-2">
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </div>
          )}
          {blobUrl && !loading && !error && (
            <iframe
              title={title || 'PDF Preview'}
              src={`${blobUrl}#zoom=${zoom}`}
              className="w-full h-full bg-white rounded-lg border border-slate-200"
            />
          )}
        </div>
      </div>
    </div>
  );
};

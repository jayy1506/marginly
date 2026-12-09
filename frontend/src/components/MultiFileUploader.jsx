import React, { useRef, useState } from 'react';
import { Upload, X, RefreshCw, CheckCircle2, AlertCircle, Loader2, Trash2, FileText } from 'lucide-react';

export const FILE_CATEGORIES = [
  { value: 'main_manuscript', label: 'Main Manuscript' },
  { value: 'reference_paper', label: 'Reference Paper' },
  { value: 'journal_guidelines', label: 'Journal Guidelines' },
  { value: 'university_guidelines', label: 'University Guidelines' },
  { value: 'research_data', label: 'Research Data' },
  { value: 'reviewer_feedback', label: 'Reviewer Feedback' },
  { value: 'tables_and_figures', label: 'Tables and Figures' },
  { value: 'supporting_material', label: 'Supporting Material' },
  { value: 'other', label: 'Other' },
];

export const MAX_FILES = 20;
export const MAX_FILE_BYTES = 20 * 1024 * 1024;
export const MAX_COMBINED_BYTES = 100 * 1024 * 1024;
const ALLOWED_EXTS = ['pdf', 'docx', 'xlsx', 'csv', 'png', 'jpg', 'jpeg'];

const formatSize = (bytes) => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
};

export const MultiFileUploader = ({
  items,
  setItems,
  onRetryFile,
  onCancelFile,
  disabled = false,
}) => {
  const inputRef = useRef(null);
  const replaceInputRef = useRef(null);
  const [replaceTargetId, setReplaceTargetId] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [localError, setLocalError] = useState('');

  const addFiles = (fileList) => {
    setLocalError('');
    const incoming = Array.from(fileList || []);
    if (incoming.length === 0) return;

    const current = [...items];
    let combinedBytes = current.reduce((sum, it) => sum + it.file.size, 0);
    const errors = [];

    for (const file of incoming) {
      if (current.length >= MAX_FILES) {
        errors.push(`Maximum ${MAX_FILES} files allowed per manuscript request.`);
        break;
      }
      const ext = (file.name.split('.').pop() || '').toLowerCase();
      if (!ALLOWED_EXTS.includes(ext)) {
        errors.push(`${file.name}: unsupported format .${ext}.`);
        continue;
      }
      if (file.size <= 0) {
        errors.push(`${file.name}: empty files are not allowed.`);
        continue;
      }
      if (file.size > MAX_FILE_BYTES) {
        errors.push(`${file.name}: exceeds 20 MB per-file limit.`);
        continue;
      }
      if (combinedBytes + file.size > MAX_COMBINED_BYTES) {
        errors.push(`${file.name}: combined size would exceed 100 MB limit.`);
        continue;
      }
      const isDup = current.some(
        (it) => it.file.name === file.name && it.file.size === file.size && it.file.lastModified === file.lastModified
      );
      if (isDup) {
        errors.push(`${file.name}: duplicate file already selected.`);
        continue;
      }
      combinedBytes += file.size;
      current.push({
        id: `${file.name}-${file.size}-${file.lastModified}-${Math.random().toString(36).slice(2, 7)}`,
        file,
        category: current.length === 0 ? 'main_manuscript' : 'supporting_material',
        instructions: '',
        status: 'selected',
        progress: null,
        error: '',
      });
    }

    if (errors.length > 0) {
      setLocalError(errors.join(' '));
    }
    setItems(current);
  };

  const handleReplace = (e) => {
    const file = e.target.files?.[0];
    if (!file || !replaceTargetId) return;
    setLocalError('');
    const ext = (file.name.split('.').pop() || '').toLowerCase();
    if (!ALLOWED_EXTS.includes(ext) || file.size > MAX_FILE_BYTES || file.size <= 0) {
      setLocalError(`Replacement file ${file.name} is invalid or exceeds 20 MB.`);
      return;
    }
    setItems((prev) =>
      prev.map((it) =>
        it.id === replaceTargetId ? { ...it, file, status: 'selected', progress: null, error: '' } : it
      )
    );
    setReplaceTargetId(null);
    e.target.value = '';
  };

  const totalBytes = items.reduce((sum, it) => sum + it.file.size, 0);

  return (
    <div className="space-y-3">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (!disabled) addFiles(e.dataTransfer.files);
        }}
        className={`border-2 border-dashed rounded-xl p-6 text-center transition ${
          dragOver ? 'border-brand-600 bg-brand-50/40' : 'border-slate-300 bg-slate-50/50 hover:border-brand-500'
        }`}
      >
        <Upload className="w-8 h-8 text-slate-400 mx-auto mb-2" />
        <input
          ref={inputRef}
          type="file"
          id="multi-file-upload"
          multiple
          disabled={disabled}
          onChange={(e) => {
            addFiles(e.target.files);
            e.target.value = '';
          }}
          accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
          className="hidden"
        />
        <input
          ref={replaceInputRef}
          type="file"
          onChange={handleReplace}
          accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
          className="hidden"
        />
        <label
          htmlFor="multi-file-upload"
          className="cursor-pointer inline-flex items-center space-x-1.5 px-4 py-2 bg-white border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 shadow-sm transition"
        >
          <span>{items.length > 0 ? 'Add More Files' : 'Choose Documents'}</span>
        </label>
        <p className="text-xs text-slate-500 mt-2">
          Drag &amp; drop multiple PDF, DOCX, XLSX, CSV, PNG, or JPG files (max {MAX_FILES} files, 20 MB/file, 100 MB total).
        </p>
      </div>

      {localError && (
        <div role="alert" className="p-2.5 bg-red-50 border border-red-200 rounded-lg text-xs text-red-700 font-medium">
          {localError}
        </div>
      )}

      {items.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
          <div className="px-4 py-2.5 bg-slate-50 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-slate-700">
              {items.length} / {MAX_FILES} files selected • Combined: {formatSize(totalBytes)} / 100 MB
            </span>
            {!disabled && (
              <button
                type="button"
                onClick={() => setItems([])}
                className="inline-flex items-center gap-1 text-red-600 hover:text-red-700 font-semibold"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Remove All</span>
              </button>
            )}
          </div>

          <div className="divide-y divide-slate-100">
            {items.map((it) => (
              <div key={it.id} className="p-3.5 space-y-2 text-xs">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <FileText className="w-4 h-4 text-slate-400 shrink-0" />
                    <div className="min-w-0">
                      <p className="font-semibold text-slate-900 truncate">{it.file.name}</p>
                      <p className="text-[11px] text-slate-500">
                        {formatSize(it.file.size)} • {(it.file.type || it.file.name.split('.').pop() || 'file').toUpperCase()}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                        it.status === 'uploaded'
                          ? 'bg-emerald-100 text-emerald-800'
                          : it.status === 'failed'
                          ? 'bg-red-100 text-red-800'
                          : it.status === 'uploading' || it.status === 'processing' || it.status === 'validating'
                          ? 'bg-blue-100 text-blue-800'
                          : 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {it.status}
                      {it.status === 'uploading' && typeof it.progress === 'number' ? ` (${it.progress}%)` : ''}
                    </span>

                    {it.status === 'uploading' && onCancelFile && (
                      <button
                        type="button"
                        onClick={() => onCancelFile(it.id)}
                        className="px-2 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded font-semibold"
                      >
                        Cancel
                      </button>
                    )}

                    {it.status === 'failed' && onRetryFile && (
                      <button
                        type="button"
                        onClick={() => onRetryFile(it.id)}
                        className="inline-flex items-center gap-1 px-2 py-1 bg-amber-100 hover:bg-amber-200 text-amber-900 rounded font-semibold"
                      >
                        <RefreshCw className="w-3 h-3" />
                        <span>Retry</span>
                      </button>
                    )}

                    {!disabled && it.status !== 'uploaded' && it.status !== 'uploading' && (
                      <>
                        <button
                          type="button"
                          onClick={() => {
                            setReplaceTargetId(it.id);
                            replaceInputRef.current?.click();
                          }}
                          className="px-2 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded font-semibold"
                        >
                          Replace
                        </button>
                        <button
                          type="button"
                          onClick={() => setItems((prev) => prev.filter((x) => x.id !== it.id))}
                          aria-label={`Remove ${it.file.name}`}
                          className="p-1 text-slate-400 hover:text-red-600"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </>
                    )}
                    {it.status === 'uploaded' && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}
                    {(it.status === 'uploading' || it.status === 'processing') && (
                      <Loader2 className="w-4 h-4 text-blue-600 animate-spin" />
                    )}
                  </div>
                </div>

                {it.status === 'uploading' && typeof it.progress === 'number' && (
                  <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
                    <div className="h-full bg-brand-600 transition-all" style={{ width: `${it.progress}%` }} />
                  </div>
                )}

                {it.error && (
                  <p className="text-[11px] text-red-600 flex items-center gap-1">
                    <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                    <span>{it.error}</span>
                  </p>
                )}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <select
                    value={it.category}
                    disabled={disabled || it.status === 'uploaded'}
                    onChange={(e) =>
                      setItems((prev) => prev.map((x) => (x.id === it.id ? { ...x, category: e.target.value } : x)))
                    }
                    aria-label={`Category for ${it.file.name}`}
                    className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs"
                  >
                    {FILE_CATEGORIES.map((c) => (
                      <option key={c.value} value={c.value}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                  <input
                    type="text"
                    value={it.instructions}
                    disabled={disabled || it.status === 'uploaded'}
                    onChange={(e) =>
                      setItems((prev) => prev.map((x) => (x.id === it.id ? { ...x, instructions: e.target.value } : x)))
                    }
                    placeholder="Optional purpose / instructions for this file..."
                    className="bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs"
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { requestsApi } from '../api/requests';
import { 
  articleSchema, 
  journalPaperSchema, 
  thesisSchema, 
  projectSchema 
} from '../schemas/requests';
import { 
  FileText, 
  BookOpen, 
  GraduationCap, 
  BarChart2, 
  Upload, 
  CheckCircle2, 
  AlertCircle, 
  Clock, 
  ShieldCheck,
  Send
} from 'lucide-react';

export const NewRequest = () => {
  const { user, isEmailVerified, resendVerification, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [track, setTrack] = useState('article');
  const [selectedFile, setSelectedFile] = useState(null);
  const [fileError, setFileError] = useState('');
  const [serverError, setServerError] = useState('');
  const [loading, setLoading] = useState(false);
  const [verificationSent, setVerificationSent] = useState(false);

  // Active Zod schema based on track
  const activeSchema = {
    article: articleSchema,
    journal_paper: journalPaperSchema,
    thesis: thesisSchema,
    project: projectSchema,
  }[track];

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm({
    resolver: zodResolver(activeSchema),
    defaultValues: {
      original_work_confirmed: false,
      deadline: '',
      notes: '',
    },
  });

  const handleTrackChange = (newTrack) => {
    setTrack(newTrack);
    reset({ original_work_confirmed: false, deadline: '', notes: '' });
    setSelectedFile(null);
    setFileError('');
    setServerError('');
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    if (file.size > 20 * 1024 * 1024) {
      setFileError('File exceeds 20 MB limit.');
      setSelectedFile(null);
      return;
    }

    const allowed = ['pdf', 'docx', 'xlsx', 'csv', 'png', 'jpg', 'jpeg'];
    const ext = file.name.split('.').pop().toLowerCase();
    if (!allowed.includes(ext)) {
      setFileError(`Unsupported format .${ext}. Allowed: PDF, DOCX, XLSX, CSV, PNG, JPG.`);
      setSelectedFile(null);
      return;
    }

    setFileError('');
    setSelectedFile(file);
  };

  const onSubmit = async (data) => {
    setServerError('');
    if (!selectedFile) {
      setFileError('Please attach your research data, notes, or source material file.');
      return;
    }

    setLoading(true);
    try {
      let createdRequest = null;
      if (track === 'article') {
        createdRequest = await requestsApi.submitArticle(data);
      } else if (track === 'journal_paper') {
        createdRequest = await requestsApi.submitJournal(data);
      } else if (track === 'thesis') {
        createdRequest = await requestsApi.submitThesis(data);
      } else if (track === 'project') {
        createdRequest = await requestsApi.submitProject(data);
      }

      // Upload manuscript file
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('kind', 'manuscript');
      await requestsApi.uploadFiles(createdRequest.id, formData);

      navigate(`/requests/${createdRequest.id}`);
    } catch (err) {
      setServerError(err.response?.data?.detail || err.message || 'Failed to submit research request.');
    } finally {
      setLoading(false);
    }
  };

  const handleResendVerification = async () => {
    try {
      await resendVerification();
      setVerificationSent(true);
    } catch (err) {
      setServerError("Could not dispatch verification email. Please try again later.");
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-10 sm:px-6">
      {/* Header */}
      <div className="mb-8 text-center sm:text-left">
        <div className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full bg-slate-100 text-slate-700 text-xs font-semibold mb-3">
          <ShieldCheck className="w-4 h-4 text-brand-600" />
          <span>Double-Blind Confidential Research Intake</span>
        </div>
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">Submit Research Work</h1>
        <p className="text-sm text-slate-500 mt-1 max-w-2xl">
          Turn your raw research data, lab findings, and project notes into publication-ready articles, journal papers, theses, and technical reports. Select your deliverable track below.
        </p>
      </div>

      {/* Email Verification Banner */}
      {!isEmailVerified && (
        <div className="mb-8 p-4 bg-amber-50 border border-amber-300 rounded-xl text-amber-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-sm">
          <div className="flex items-start space-x-3">
            <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-amber-800">Email Verification Required</p>
              <p className="text-xs text-amber-700 mt-0.5">
                Please verify your email address (<strong>{user?.email}</strong>) before submitting a research request.
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={handleResendVerification}
              disabled={verificationSent}
              className="text-xs font-semibold px-3 py-1.5 bg-amber-200 hover:bg-amber-300 text-amber-900 rounded-lg transition"
            >
              {verificationSent ? "Email Sent ✓" : "Resend Email"}
            </button>
            <button
              onClick={refreshUser}
              className="text-xs font-semibold px-3 py-1.5 bg-white border border-amber-300 text-amber-800 rounded-lg hover:bg-amber-50 transition"
            >
              I Verified, Refresh
            </button>
          </div>
        </div>
      )}

      {/* Track Selector Tabs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-8">
        {[
          { key: 'article', label: 'Article Creation', price: '₹1,000 fixed', icon: FileText, color: 'text-blue-600' },
          { key: 'journal_paper', label: 'Journal Paper', price: '₹3,000 fixed', icon: BookOpen, color: 'text-indigo-600' },
          { key: 'thesis', label: 'Thesis Package', price: 'Quote after review', icon: GraduationCap, color: 'text-purple-600' },
          { key: 'project', label: 'Project Report', price: 'Quote after review', icon: BarChart2, color: 'text-emerald-600' },
        ].map((item) => {
          const Icon = item.icon;
          const active = track === item.key;
          return (
            <button
              key={item.key}
              type="button"
              onClick={() => handleTrackChange(item.key)}
              className={`p-4 rounded-xl border text-left transition relative ${
                active 
                  ? 'border-brand-600 bg-brand-50/50 shadow-sm ring-1 ring-brand-600' 
                  : 'border-slate-200 bg-white hover:bg-slate-50'
              }`}
            >
              <Icon className={`w-6 h-6 mb-2 ${item.color}`} />
              <p className="text-sm font-bold text-slate-900">{item.label}</p>
              <p className="text-xs font-semibold text-brand-700 mt-0.5">{item.price}</p>
            </button>
          );
        })}
      </div>

      {serverError && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-red-500" />
          <span>{serverError}</span>
        </div>
      )}

      {/* Dynamic Service Form */}
      <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
        <div>
          <h2 className="text-lg font-bold text-slate-900 mb-1">
            {track === 'article' && '1. Research Article Details (₹1,000 Fixed Fee)'}
            {track === 'journal_paper' && '1. Journal Manuscript Details (₹3,000 Fixed Fee)'}
            {track === 'thesis' && '1. Master/PhD Thesis Details (Quote After Review)'}
            {track === 'project' && '1. Project & Technical Report Details (Quote After Review)'}
          </h2>
          <p className="text-xs text-slate-500">Provide complete academic details for your editorial team</p>
        </div>

        {/* Common Field: Manuscript Title */}
        <div>
          <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
            Manuscript / Paper Title *
          </label>
          <input
            type="text"
            {...register('title')}
            placeholder="e.g. Robust Optimization Frameworks for Decentralized Microgrids"
            className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white transition"
          />
          {errors.title && <p className="text-xs text-red-500 mt-1">{errors.title.message}</p>}
        </div>

        {/* Track Specific Fields: Article */}
        {track === 'article' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Word Count *
              </label>
              <input
                type="number"
                {...register('word_count')}
                placeholder="e.g. 5500"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.word_count && <p className="text-xs text-red-500 mt-1">{errors.word_count.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Research Area / Discipline *
              </label>
              <input
                type="text"
                {...register('research_area')}
                placeholder="e.g. Electrical Engineering / Renewable Energy"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.research_area && <p className="text-xs text-red-500 mt-1">{errors.research_area.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Target Journal or Audience *
              </label>
              <input
                type="text"
                {...register('target_journal_or_audience')}
                placeholder="e.g. IEEE Transactions on Smart Grid"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.target_journal_or_audience && <p className="text-xs text-red-500 mt-1">{errors.target_journal_or_audience.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Citation Style *
              </label>
              <select
                {...register('citation_style')}
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              >
                <option value="">Select Citation Style</option>
                <option value="IEEE">IEEE</option>
                <option value="APA 7th">APA 7th</option>
                <option value="Harvard">Harvard</option>
                <option value="Chicago">Chicago</option>
                <option value="MLA 9th">MLA 9th</option>
                <option value="Vancouver">Vancouver</option>
              </select>
              {errors.citation_style && <p className="text-xs text-red-500 mt-1">{errors.citation_style.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Scope of Help Required *
              </label>
              <input
                type="text"
                {...register('help_needed')}
                placeholder="e.g. Comprehensive grammar editing, figure cross-referencing, and abstract polishing"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.help_needed && <p className="text-xs text-red-500 mt-1">{errors.help_needed.message}</p>}
            </div>
          </div>
        )}

        {/* Track Specific Fields: Journal Paper */}
        {track === 'journal_paper' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Academic Discipline *
              </label>
              <input
                type="text"
                {...register('field')}
                placeholder="e.g. Biomedical Sciences / Molecular Biology"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.field && <p className="text-xs text-red-500 mt-1">{errors.field.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Target Journal & Formatting Template *
              </label>
              <input
                type="text"
                {...register('target_journal_and_template')}
                placeholder="e.g. Nature Communications / Standard 2-column LaTeX"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.target_journal_and_template && <p className="text-xs text-red-500 mt-1">{errors.target_journal_and_template.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Co-Authors (Optional)
              </label>
              <input
                type="text"
                {...register('co_authors')}
                placeholder="e.g. Dr. Jane Smith, Prof. Alan Turing"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Citation Style *
              </label>
              <select
                {...register('citation_style')}
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              >
                <option value="">Select Citation Style</option>
                <option value="APA 7th">APA 7th</option>
                <option value="IEEE">IEEE</option>
                <option value="Springer Nature">Springer Nature</option>
                <option value="Elsevier Standard">Elsevier Standard</option>
                <option value="Chicago Author-Date">Chicago Author-Date</option>
              </select>
              {errors.citation_style && <p className="text-xs text-red-500 mt-1">{errors.citation_style.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Manuscript Abstract *
              </label>
              <textarea
                rows={3}
                {...register('abstract')}
                placeholder="Paste the abstract of your paper..."
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.abstract && <p className="text-xs text-red-500 mt-1">{errors.abstract.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Methodology Summary *
              </label>
              <textarea
                rows={2}
                {...register('methodology_summary')}
                placeholder="Briefly describe key experimental/theoretical methodology..."
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.methodology_summary && <p className="text-xs text-red-500 mt-1">{errors.methodology_summary.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Required Editorial Services *
              </label>
              <input
                type="text"
                {...register('services_needed')}
                placeholder="e.g. Statistical consistency check, reference verification, and journal compliance"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.services_needed && <p className="text-xs text-red-500 mt-1">{errors.services_needed.message}</p>}
            </div>
          </div>
        )}

        {/* Track Specific Fields: Thesis */}
        {track === 'thesis' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Degree & University *
              </label>
              <input
                type="text"
                {...register('degree_and_university')}
                placeholder="e.g. Ph.D. in Computer Science, IIT Bombay"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.degree_and_university && <p className="text-xs text-red-500 mt-1">{errors.degree_and_university.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Academic Department *
              </label>
              <input
                type="text"
                {...register('department')}
                placeholder="e.g. Department of Mechanical Engineering"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.department && <p className="text-xs text-red-500 mt-1">{errors.department.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Research Supervisor Name *
              </label>
              <input
                type="text"
                {...register('supervisor')}
                placeholder="e.g. Prof. Rajiv Sharma"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.supervisor && <p className="text-xs text-red-500 mt-1">{errors.supervisor.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Total Page Count *
              </label>
              <input
                type="number"
                {...register('page_count')}
                placeholder="e.g. 185"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.page_count && <p className="text-xs text-red-500 mt-1">{errors.page_count.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Chapters Needing Review *
              </label>
              <input
                type="text"
                {...register('chapters_needing_help')}
                placeholder="e.g. Chapter 3 (Methodology), Chapter 4 (Results & Discussion)"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.chapters_needing_help && <p className="text-xs text-red-500 mt-1">{errors.chapters_needing_help.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Services Required *
              </label>
              <input
                type="text"
                {...register('services_needed')}
                placeholder="e.g. Thesis formatting per university manual, bibliography alignment, grammar audit"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.services_needed && <p className="text-xs text-red-500 mt-1">{errors.services_needed.message}</p>}
            </div>
          </div>
        )}

        {/* Track Specific Fields: Project */}
        {track === 'project' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Project Domain / Topic *
              </label>
              <input
                type="text"
                {...register('domain')}
                placeholder="e.g. Machine Learning & Predictive Healthcare"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.domain && <p className="text-xs text-red-500 mt-1">{errors.domain.message}</p>}
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Technologies / Tools Used *
              </label>
              <input
                type="text"
                {...register('tech_used')}
                placeholder="e.g. PyTorch, FastAPI, Docker, PostgreSQL"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.tech_used && <p className="text-xs text-red-500 mt-1">{errors.tech_used.message}</p>}
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
                Services Needed *
              </label>
              <input
                type="text"
                {...register('services_needed')}
                placeholder="e.g. Technical report structuring, executive summary drafting, results visualization review"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
              {errors.services_needed && <p className="text-xs text-red-500 mt-1">{errors.services_needed.message}</p>}
            </div>
          </div>
        )}

        {/* Deadline & Notes */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-100">
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
              Target Deadline (Optional)
            </label>
            <input
              type="date"
              {...register('deadline')}
              className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">
              Additional Editorial Notes
            </label>
            <input
              type="text"
              {...register('notes')}
              placeholder="Any specific reviewer comments or instructions..."
              className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
        </div>

        {/* File Upload Section */}
        <div className="pt-2 border-t border-slate-100">
          <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-2">
            Upload Research Materials / Raw Data / Draft Notes (.pdf, .docx, .xlsx, .csv — max 20 MB) *
          </label>
          <div className="border-2 border-dashed border-slate-300 rounded-xl p-6 text-center hover:border-brand-500 bg-slate-50/50 transition">
            <Upload className="w-8 h-8 text-slate-400 mx-auto mb-2" />
            <input
              type="file"
              id="file-upload"
              onChange={handleFileChange}
              accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
              className="hidden"
            />
            <label
              htmlFor="file-upload"
              className="cursor-pointer inline-flex items-center space-x-1.5 px-4 py-2 bg-white border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 hover:bg-slate-50 shadow-sm transition"
            >
              <span>Choose Document</span>
            </label>
            {selectedFile ? (
              <p className="text-xs text-brand-600 font-semibold mt-2">
                Selected: {selectedFile.name} ({(selectedFile.size / 1024 / 1024).toFixed(2)} MB)
              </p>
            ) : (
              <p className="text-xs text-slate-500 mt-2">
                PDF, Word document, or spreadsheet up to 20 MB
              </p>
            )}
            {fileError && <p className="text-xs text-red-500 font-semibold mt-1">{fileError}</p>}
          </div>
        </div>

        {/* Mandatory Academic Integrity Checkbox */}
        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
          <label className="flex items-start space-x-3 cursor-pointer">
            <input
              type="checkbox"
              {...register('original_work_confirmed')}
              className="w-4 h-4 text-brand-600 rounded border-slate-300 focus:ring-brand-500 mt-0.5"
            />
            <span className="text-xs font-semibold text-slate-800 leading-relaxed">
              I confirm that all provided research data, experimental results, and notes are my own original research, and I am engaging Marginly to structure, draft, analyze, and format these materials into a publication-ready deliverable. *
            </span>
          </label>
          {errors.original_work_confirmed && (
            <p className="text-xs text-red-600 font-semibold mt-2 ml-7">
              {errors.original_work_confirmed.message}
            </p>
          )}
        </div>

        {/* Submit Button */}
        <div className="pt-2 flex items-center justify-between">
          <div className="text-xs text-slate-500 flex items-center space-x-1.5">
            <Clock className="w-4 h-4 text-slate-400" />
            <span>Turnaround: Ready within ~24 hours after approval</span>
          </div>

          <button
            type="submit"
            disabled={loading || !isEmailVerified}
            className="inline-flex items-center space-x-2 px-6 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-sm shadow-md hover:shadow transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Send className="w-4 h-4" />
            <span>{loading ? 'Submitting Manuscript...' : 'Submit Manuscript'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};

import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { requestsApi } from '../api/requests';
import { FileText, GraduationCap, BarChart2, ShieldCheck, AlertCircle, UploadCloud, Info } from 'lucide-react';

export const NewRequest = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const defaultType = searchParams.get('type') || 'article';

  const [serviceType, setServiceType] = useState(defaultType);
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState('');
  const [filesToUpload, setFilesToUpload] = useState([]);

  const { register, handleSubmit, formState: { errors } } = useForm({
    defaultValues: {
      contact_email: user?.email || '',
      service_type: defaultType,
    }
  });

  const handleFileChange = (e) => {
    if (e.target.files) {
      const selected = Array.from(e.target.files);
      setFilesToUpload((prev) => [...prev, ...selected]);
    }
  };

  const removeFile = (index) => {
    setFilesToUpload((prev) => prev.filter((_, i) => i !== index));
  };

  const onSubmit = async (data) => {
    setServerError('');
    setSubmitting(true);
    try {
      const payload = {
        service_type: serviceType,
        title: data.title,
        co_authors: data.co_authors || null,
        contact_email: data.contact_email,
        research_area: data.research_area,
        details: data.details,
        is_own_work_confirmed: data.is_own_work_confirmed,
      };

      if (serviceType === 'thesis' || serviceType === 'project') {
        payload.university = data.university;
        payload.page_count = parseInt(data.page_count, 10);
        payload.deadline = data.deadline || null;
        payload.requirements = data.requirements || null;
      }

      // 1. Create Request
      const createdRequest = await requestsApi.createRequest(payload);

      // 2. Upload any selected initial files
      if (filesToUpload.length > 0) {
        for (const file of filesToUpload) {
          try {
            await requestsApi.uploadFile(createdRequest.id, file, 'draft');
          } catch (uploadErr) {
            console.error('File upload warning:', uploadErr);
          }
        }
      }

      navigate(`/requests/${createdRequest.id}`);
    } catch (err) {
      setServerError(
        err.response?.data?.detail?.[0]?.msg ||
        err.response?.data?.detail ||
        'Failed to submit request. Please check required fields.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-10 sm:px-6">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">Submit Research Manuscript</h1>
        <p className="text-slate-600 mt-2 text-sm">
          Select your submission track and provide your manuscript specifications for peer editorial review.
        </p>
      </div>

      {serverError && (
        <div className="mb-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl text-sm flex items-start space-x-2.5">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-red-500 mt-0.5" />
          <span>{serverError}</span>
        </div>
      )}

      {/* 1. Service Type Selector */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm mb-8">
        <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 mb-3">
          Step 1: Choose Review Track
        </label>
        <div className="grid sm:grid-cols-3 gap-4">
          <button
            type="button"
            onClick={() => setServiceType('article')}
            className={`p-4 rounded-xl border text-left flex flex-col justify-between transition-all ${
              serviceType === 'article'
                ? 'border-brand-600 bg-brand-50/60 ring-2 ring-brand-500/20 shadow-sm'
                : 'border-slate-200 hover:border-slate-300'
            }`}
          >
            <div>
              <div className="w-9 h-9 rounded-lg bg-blue-100 text-blue-600 flex items-center justify-center mb-3">
                <FileText className="w-5 h-5" />
              </div>
              <h4 className="font-bold text-slate-900 text-sm">Research Article</h4>
              <p className="text-xs text-slate-500 mt-1">Journal & conference paper proofing</p>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-200/60">
              <span className="text-[11px] font-semibold text-brand-700 uppercase">Fixed Review Fee</span>
              <p className="text-lg font-black text-slate-900">₹1,000</p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => setServiceType('thesis')}
            className={`p-4 rounded-xl border text-left flex flex-col justify-between transition-all ${
              serviceType === 'thesis'
                ? 'border-brand-600 bg-brand-50/60 ring-2 ring-brand-500/20 shadow-sm'
                : 'border-slate-200 hover:border-slate-300'
            }`}
          >
            <div>
              <div className="w-9 h-9 rounded-lg bg-purple-100 text-purple-600 flex items-center justify-center mb-3">
                <GraduationCap className="w-5 h-5" />
              </div>
              <h4 className="font-bold text-slate-900 text-sm">Thesis / Dissertation</h4>
              <p className="text-xs text-slate-500 mt-1">Multi-chapter structural review</p>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-200/60">
              <span className="text-[11px] font-semibold text-purple-700 uppercase">Custom Fee</span>
              <p className="text-sm font-bold text-slate-800">Set after review</p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => setServiceType('project')}
            className={`p-4 rounded-xl border text-left flex flex-col justify-between transition-all ${
              serviceType === 'project'
                ? 'border-brand-600 bg-brand-50/60 ring-2 ring-brand-500/20 shadow-sm'
                : 'border-slate-200 hover:border-slate-300'
            }`}
          >
            <div>
              <div className="w-9 h-9 rounded-lg bg-emerald-100 text-emerald-600 flex items-center justify-center mb-3">
                <BarChart2 className="w-5 h-5" />
              </div>
              <h4 className="font-bold text-slate-900 text-sm">Research Project</h4>
              <p className="text-xs text-slate-500 mt-1">Data analysis & technical reports</p>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-200/60">
              <span className="text-[11px] font-semibold text-emerald-700 uppercase">Custom Fee</span>
              <p className="text-sm font-bold text-slate-800">Set after review</p>
            </div>
          </button>
        </div>
      </div>

      {/* 2. Submission Form */}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm space-y-5">
          <h3 className="text-base font-bold text-slate-900 pb-2 border-b border-slate-100">
            Step 2: Manuscript & Author Information
          </h3>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
              Manuscript / Work Title *
            </label>
            <input
              type="text"
              {...register('title', { required: 'Title is required', minLength: { value: 3, message: 'Minimum 3 characters' } })}
              placeholder="e.g., Deep Learning Strategies for Low-Latency Genomic Sequence Alignment"
              className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white"
            />
            {errors.title && <p className="text-xs text-red-500 mt-1">{errors.title.message}</p>}
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
                Primary Research Area *
              </label>
              <input
                type="text"
                {...register('research_area', { required: 'Research area is required' })}
                placeholder="e.g., Computational Biology, Macroeconomics"
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white"
              />
              {errors.research_area && <p className="text-xs text-red-500 mt-1">{errors.research_area.message}</p>}
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
                Contact Email *
              </label>
              <input
                type="email"
                {...register('contact_email', { required: 'Contact email is required' })}
                className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white"
              />
              {errors.contact_email && <p className="text-xs text-red-500 mt-1">{errors.contact_email.message}</p>}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
              Co-Authors (Optional)
            </label>
            <input
              type="text"
              {...register('co_authors')}
              placeholder="e.g., Prof. H. Zhang, Dr. M. Gomez"
              className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white"
            />
          </div>

          {/* Dynamic Section for Thesis and Project */}
          {(serviceType === 'thesis' || serviceType === 'project') && (
            <div className="pt-4 border-t border-slate-100 bg-brand-50/40 -mx-6 -mb-5 p-6 rounded-b-2xl space-y-4">
              <div className="flex items-center space-x-2 text-brand-800 text-xs font-bold uppercase tracking-wider">
                <Info className="w-4 h-4 text-brand-600" />
                <span>{serviceType === 'thesis' ? 'Thesis' : 'Project'} Specific Evaluation Metrics</span>
              </div>

              <div className="grid sm:grid-cols-3 gap-4">
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
                    University / Department / Organization *
                  </label>
                  <input
                    type="text"
                    {...register('university', {
                      required: (serviceType === 'thesis' || serviceType === 'project') ? 'University/Institution is required' : false,
                    })}
                    placeholder="e.g., Oxford University, Department of Physics"
                    className="w-full text-sm bg-white border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                  {errors.university && <p className="text-xs text-red-500 mt-1">{errors.university.message}</p>}
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
                    Page Count *
                  </label>
                  <input
                    type="number"
                    min="1"
                    {...register('page_count', {
                      required: (serviceType === 'thesis' || serviceType === 'project') ? 'Estimated page count is required' : false,
                      valueAsNumber: true,
                    })}
                    placeholder="e.g., 120"
                    className="w-full text-sm bg-white border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                  {errors.page_count && <p className="text-xs text-red-500 mt-1">{errors.page_count.message}</p>}
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
                    Target Submission Deadline
                  </label>
                  <input
                    type="date"
                    {...register('deadline')}
                    className="w-full text-sm bg-white border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
                    Specific University Requirements / Style Guide
                  </label>
                  <input
                    type="text"
                    {...register('requirements')}
                    placeholder="e.g., APA 7th Edition, Harvard reference format"
                    className="w-full text-sm bg-white border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
              Manuscript Abstract & Review Instructions *
            </label>
            <textarea
              rows="4"
              {...register('details', { required: 'Please describe your work or paste the abstract' })}
              placeholder="Provide the abstract of your work, specific chapters or sections you want emphasized, or target journal guidelines..."
              className="w-full text-sm bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white"
            ></textarea>
            {errors.details && <p className="text-xs text-red-500 mt-1">{errors.details.message}</p>}
          </div>

          {/* Initial File Upload Selection */}
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1.5">
              Attach Draft Manuscript & Supporting Files (Optional now, can also add later)
            </label>
            <div className="border border-dashed border-slate-300 rounded-xl p-4 bg-slate-50 hover:bg-slate-100 transition cursor-pointer relative">
              <input
                type="file"
                multiple
                onChange={handleFileChange}
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
              <div className="flex items-center space-x-3 text-slate-600">
                <UploadCloud className="w-6 h-6 text-brand-600 flex-shrink-0" />
                <div className="text-xs">
                  <p className="font-semibold text-slate-800">Click to browse files (PDF, Word DOCX, ZIP)</p>
                  <p className="text-slate-400">Attach initial draft chapters, raw data files, or charts</p>
                </div>
              </div>
            </div>

            {filesToUpload.length > 0 && (
              <div className="mt-3 space-y-1.5">
                {filesToUpload.map((f, i) => (
                  <div key={i} className="flex items-center justify-between bg-slate-100 px-3 py-1.5 rounded-lg text-xs">
                    <span className="truncate max-w-xs font-medium text-slate-700">{f.name}</span>
                    <button
                      type="button"
                      onClick={() => removeFile(i)}
                      className="text-red-500 hover:text-red-700 font-bold ml-2"
                    >
                      Remove
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* 3. Mandatory Ethics Checkbox */}
        <div className="bg-amber-50/70 border border-amber-200 rounded-2xl p-6">
          <div className="flex items-start space-x-3">
            <input
              type="checkbox"
              id="is_own_work_confirmed"
              {...register('is_own_work_confirmed', {
                required: 'You must confirm that this is your own original research work.',
              })}
              className="mt-1 w-4 h-4 text-brand-600 rounded border-slate-300 focus:ring-brand-500"
            />
            <label htmlFor="is_own_work_confirmed" className="text-xs sm:text-sm text-slate-800 leading-relaxed">
              <span className="font-bold text-slate-900 block mb-0.5">Academic Integrity & Authorship Declaration:</span>
              I solemnly confirm that the submitted work is my own original research and writing. I understand that ScholarDesk provides editorial, formatting, and advisory feedback only, and does not author academic manuscripts on behalf of researchers.
            </label>
          </div>
          {errors.is_own_work_confirmed && (
            <p className="text-xs text-red-600 font-semibold mt-2 pl-7">{errors.is_own_work_confirmed.message}</p>
          )}
        </div>

        {/* Submit Button */}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="w-full sm:w-auto px-8 py-3.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold rounded-xl text-sm transition shadow-md flex items-center justify-center space-x-2"
          >
            <ShieldCheck className="w-5 h-5" />
            <span>{submitting ? 'Submitting for Review...' : 'Submit Manuscript for Review'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};

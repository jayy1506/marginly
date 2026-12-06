import React, { useState } from 'react';
import { toolsApi } from '../api/tools';
import { CheckCircle2, FileSearch, BookOpen, ShieldCheck, AlertCircle } from 'lucide-react';

export const AcademicTools = () => {
  const [title, setTitle] = useState('');
  const [abstract, setAbstract] = useState('');
  const [bodyText, setBodyText] = useState('');
  const [referencesText, setReferencesText] = useState('');
  const [journalStyle, setJournalStyle] = useState('IEEE');
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleRunReport = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await toolsApi.readinessReport({
        title: title || 'Untitled Manuscript',
        abstract: abstract || bodyText.slice(0, 500),
        body_text: bodyText,
        references_text: referencesText,
        journal_style: journalStyle,
      });
      setReport(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not analyze manuscript text.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 py-10 sm:px-6 space-y-8">
      <div className="text-center space-y-2">
        <div className="inline-flex items-center space-x-1.5 bg-brand-50 border border-brand-200 text-brand-700 px-3 py-1 rounded-full text-xs font-bold">
          <FileSearch className="w-3.5 h-3.5" />
          <span>Free Deterministic Pre-Submission Tools</span>
        </div>
        <h1 className="text-3xl font-bold text-slate-900">Academic Manuscript Readiness Analyzer</h1>
        <p className="text-xs sm:text-sm text-slate-500 max-w-2xl mx-auto">
          Run deterministic word counts, abstract structure checks, section detection, citation-reference consistency, DOI syntax verification, readability scoring, and statistical reporting checks — processed locally on our server without external AI transmission.
        </p>
      </div>

      <form onSubmit={handleRunReport} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Manuscript Title</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Efficient Consensus in Edge Networks"
              className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Target Citation Style</label>
            <select
              value={journalStyle}
              onChange={(e) => setJournalStyle(e.target.value)}
              className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
            >
              <option value="IEEE">IEEE</option>
              <option value="APA">APA</option>
              <option value="Springer">Springer</option>
              <option value="Elsevier">Elsevier</option>
              <option value="MLA">MLA</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Abstract</label>
          <textarea
            rows={3}
            value={abstract}
            onChange={(e) => setAbstract(e.target.value)}
            placeholder="Paste your abstract here..."
            className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Manuscript Body Text *</label>
          <textarea
            required
            rows={7}
            value={bodyText}
            onChange={(e) => setBodyText(e.target.value)}
            placeholder="Paste your manuscript sections (Introduction, Methods, Results, Discussion, Conclusion)..."
            className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">References List (One per line)</label>
          <textarea
            rows={4}
            value={referencesText}
            onChange={(e) => setReferencesText(e.target.value)}
            placeholder="[1] Author A., Title, DOI: 10.1109/EXAMPLE.2025.001"
            className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5"
          />
        </div>

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-xs flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white text-xs font-bold rounded-xl shadow-sm transition disabled:opacity-50"
        >
          {loading ? 'Analyzing Manuscript...' : 'Generate Pre-Submission Readiness Report'}
        </button>
      </form>

      {report && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 className="text-lg font-bold text-slate-900 flex items-center space-x-2">
              <BookOpen className="w-5 h-5 text-brand-600" />
              <span>Pre-Submission Readiness Report</span>
            </h2>
            <span className="text-[11px] text-slate-400">Deterministic Screening</span>
          </div>

          <div className="grid sm:grid-cols-3 gap-4 text-xs">
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
              <p className="font-bold text-slate-700 uppercase text-[10px]">Word & Character Count</p>
              <p className="text-xl font-black text-slate-900 mt-1">{report.word_counts.word_count} words</p>
              <p className="text-slate-500 mt-1">{report.word_counts.sentence_count} sentences • ~{report.word_counts.estimated_reading_minutes} min read</p>
            </div>
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
              <p className="font-bold text-slate-700 uppercase text-[10px]">Abstract Structure</p>
              <p className="text-xl font-black text-slate-900 mt-1">{report.abstract_check.structure_score}</p>
              <p className="text-slate-500 mt-1">{report.abstract_check.word_count} words</p>
            </div>
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200">
              <p className="font-bold text-slate-700 uppercase text-[10px]">Readability (Flesch Ease)</p>
              <p className="text-xl font-black text-slate-900 mt-1">{report.readability.flesch_reading_ease ?? 'N/A'}</p>
              <p className="text-slate-500 mt-1">Grade: {report.readability.flesch_kincaid_grade ?? 'N/A'}</p>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4 text-xs">
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
              <p className="font-bold text-slate-800">Sections ({report.section_analysis.completeness_ratio})</p>
              <p className="text-slate-600">
                Missing: {report.section_analysis.missing_sections.length ? report.section_analysis.missing_sections.join(', ') : 'None detected'}
              </p>
              <p className="font-bold text-slate-800 pt-2">References & DOIs</p>
              <p className="text-slate-600">
                Total refs: {report.duplicate_references.total_references} • Duplicates: {report.duplicate_references.duplicate_count} • DOIs: {report.doi_verification.dois_detected}
              </p>
            </div>
            <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
              <p className="font-bold text-slate-800">Statistical Reporting ({report.statistical_reporting.score})</p>
              <ul className="space-y-1 text-slate-600">
                {Object.entries(report.statistical_reporting.checks).map(([k, v]) => (
                  <li key={k} className="flex items-center space-x-1.5">
                    <CheckCircle2 className={`w-3.5 h-3.5 ${v ? 'text-emerald-600' : 'text-slate-300'}`} />
                    <span>{k.replace(/_/g, ' ')}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-[11px] text-amber-900 flex items-center space-x-2">
            <ShieldCheck className="w-4 h-4 text-amber-600 flex-shrink-0" />
            <span>{report.disclaimer}</span>
          </div>
        </div>
      )}
    </div>
  );
};

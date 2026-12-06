import React, { useState, useEffect } from 'react';
import { useParams, Link, useSearchParams } from 'react-router-dom';
import { growthApi } from '../api/growth';
import { CheckCircle2, ArrowRight, ShieldCheck } from 'lucide-react';

const SEO_SERVICES = {
  'research-paper-editing': { title: 'Research Paper Editing', desc: 'Language clarity, structure, and academic tone editing for research articles (₹1,000 fixed, 1-day turnaround).', track: 'article' },
  'journal-manuscript-formatting': { title: 'Journal Manuscript Formatting', desc: '2-column IEEE, Springer, and Elsevier template formatting with reference alignment (₹3,000 fixed, 3-day turnaround).', track: 'journal_paper' },
  'ieee-paper-formatting': { title: 'IEEE Paper Formatting', desc: 'Strict IEEE conference & transactions layout, figure DPI, and numbered citation formatting.', track: 'journal_paper' },
  'thesis-editing': { title: 'Thesis Editing & Structuring', desc: 'Chapter-by-chapter academic editing and university template compliance (custom quote after review).', track: 'thesis' },
  'dissertation-proofreading': { title: 'Dissertation Proofreading', desc: 'Comprehensive doctoral dissertation proofreading, consistency, and bibliography verification.', track: 'thesis' },
  'academic-english-editing': { title: 'Academic English Editing', desc: 'Scholarly grammar, clarity, and conciseness review without altering author voice.', track: 'article' },
  'statistical-review': { title: 'Statistical Methodology Review', desc: 'Verification of statistical reporting, test selection, and results presentation.', track: 'journal_paper' },
  'reference-formatting': { title: 'Reference & Citation Formatting', desc: 'APA, IEEE, Harvard, Chicago, and Vancouver bibliography alignment and DOI checks.', track: 'article' },
  'research-manuscript-review': { title: 'Research Manuscript Technical Review', desc: 'Double-blind pre-submission manuscript review and actionable editorial feedback.', track: 'journal_paper' },
  'pre-submission-checks': { title: 'Pre-Submission Manuscript Checks', desc: 'Free deterministic manuscript health check plus optional human editorial screening.', track: 'article' },
};

export const ServicesCatalog = () => {
  const { slug } = useParams();
  const [searchParams] = useSearchParams();
  const [packages, setPackages] = useState([]);
  const [leadForm, setLeadForm] = useState({ name: '', email: '', manuscript_type: 'article', consent: false, notes: '' });
  const [leadStatus, setLeadStatus] = useState('');

  const activeService = slug ? SEO_SERVICES[slug] : null;

  useEffect(() => {
    document.title = activeService
      ? `${activeService.title} | Marginly`
      : 'Academic Editorial Services & Packages | Marginly';
    growthApi.getPackages().then(setPackages).catch(() => {});
  }, [slug, activeService]);

  const handleLeadSubmit = async (e) => {
    e.preventDefault();
    setLeadStatus('Submitting...');
    try {
      await growthApi.captureLead({
        ...leadForm,
        service_interest: activeService?.track || leadForm.manuscript_type,
        utm_source: searchParams.get('utm_source'),
        utm_medium: searchParams.get('utm_medium'),
        utm_campaign: searchParams.get('utm_campaign'),
      });
      setLeadStatus('Enquiry received! Our editorial team will respond shortly.');
      setLeadForm({ name: '', email: '', manuscript_type: 'article', consent: false, notes: '' });
    } catch {
      setLeadStatus('Could not submit enquiry. Please verify your details.');
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 py-10 sm:px-6 space-y-10">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold text-slate-900">
          {activeService ? activeService.title : 'Academic Editorial & Formatting Services'}
        </h1>
        <p className="text-sm text-slate-600 max-w-2xl mx-auto">
          {activeService
            ? activeService.desc
            : 'Transparent fixed-price and custom-quoted academic editorial packages. Zero hidden fees and strict double-blind confidentiality.'}
        </p>
      </div>

      {/* Packages Grid */}
      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-5">
        {packages.map((pkg) => (
          <div key={pkg.key} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">{pkg.name}</h2>
              <p className="text-xl font-black text-brand-600 mt-1">
                {pkg.price_inr ? `₹${pkg.price_inr.toLocaleString()}` : 'Custom Quote'}
              </p>
              <p className="text-[11px] text-slate-400 mt-0.5">Turnaround: {pkg.turnaround} • Revisions: {pkg.revision_limit}</p>
              <ul className="mt-3 space-y-1.5 text-xs text-slate-600">
                {pkg.deliverables.map((d) => (
                  <li key={d} className="flex items-start space-x-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 flex-shrink-0 mt-0.5" />
                    <span>{d}</span>
                  </li>
                ))}
              </ul>
            </div>
            <Link to="/new-request" className="mt-4 inline-flex items-center justify-center space-x-1 py-2 bg-brand-50 hover:bg-brand-100 text-brand-700 text-xs font-bold rounded-lg">
              <span>Start Order</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        ))}
      </div>

      {/* SEO Specialized Service Directory */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-base font-bold text-slate-900 mb-3">Specialized Academic Services</h2>
        <div className="grid sm:grid-cols-2 md:grid-cols-5 gap-2 text-xs">
          {Object.entries(SEO_SERVICES).map(([key, item]) => (
            <Link key={key} to={`/services/${key}`} className="p-2.5 rounded-lg bg-slate-50 hover:bg-brand-50 text-slate-700 hover:text-brand-700 font-medium border border-slate-200">
              {item.title}
            </Link>
          ))}
        </div>
      </div>

      {/* Public Lead Capture Form */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 sm:p-8 max-w-2xl mx-auto shadow-sm">
        <h2 className="text-lg font-bold text-slate-900 mb-1">Request a Free Editorial Assessment</h2>
        <p className="text-xs text-slate-500 mb-4 flex items-center space-x-1">
          <ShieldCheck className="w-4 h-4 text-emerald-600" />
          <span>Confidential enquiry — we collect only your name, email, and manuscript type.</span>
        </p>
        <form onSubmit={handleLeadSubmit} className="space-y-3 text-xs">
          <div className="grid sm:grid-cols-2 gap-3">
            <input required type="text" placeholder="Your Name *" value={leadForm.name} onChange={(e) => setLeadForm({ ...leadForm, name: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
            <input required type="email" placeholder="Academic Email *" value={leadForm.email} onChange={(e) => setLeadForm({ ...leadForm, email: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
          <select value={leadForm.manuscript_type} onChange={(e) => setLeadForm({ ...leadForm, manuscript_type: e.target.value })} className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5">
            <option value="article">Research Article (₹1,000)</option>
            <option value="journal_paper">Journal Paper (₹3,000)</option>
            <option value="thesis">Thesis / Dissertation (Custom Quote)</option>
            <option value="project">Research Project (Custom Quote)</option>
          </select>
          <textarea rows={2} placeholder="Brief note about your target journal or timeline..." value={leadForm.notes} onChange={(e) => setLeadForm({ ...leadForm, notes: e.target.value })} className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          <label className="flex items-center space-x-2 text-slate-600">
            <input type="checkbox" checked={leadForm.consent} onChange={(e) => setLeadForm({ ...leadForm, consent: e.target.checked })} />
            <span>I consent to receive a response regarding this enquiry.</span>
          </label>
          <button type="submit" className="px-5 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-bold rounded-xl">Submit Enquiry</button>
          {leadStatus && <p className="text-xs font-semibold text-brand-700 mt-2">{leadStatus}</p>}
        </form>
      </div>
    </div>
  );
};

import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { growthApi } from '../api/growth';
import { Compass, CheckCircle2 } from 'lucide-react';

export const Onboarding = () => {
  const [sessionId] = useState(() => {
    const saved = localStorage.getItem('marginly_onboarding_sid');
    if (saved) return saved;
    const fresh = `onb_${Math.random().toString(36).slice(2, 10)}`;
    localStorage.setItem('marginly_onboarding_sid', fresh);
    return fresh;
  });

  const [form, setForm] = useState({
    manuscript_type: 'article',
    service_needed: 'editing',
    target_journal: '',
    word_count: 3000,
    deadline: '',
    formatting_required: false,
    statistical_review_required: false,
  });
  const [recommendation, setRecommendation] = useState(null);
  const [savedNotice, setSavedNotice] = useState('');

  useEffect(() => {
    growthApi.getOnboarding(sessionId).then((res) => {
      if (res.draft) {
        setForm({
          manuscript_type: res.draft.manuscript_type || 'article',
          service_needed: res.draft.service_needed || 'editing',
          target_journal: res.draft.target_journal || '',
          word_count: res.draft.word_count || 3000,
          deadline: res.draft.deadline || '',
          formatting_required: res.draft.formatting_required,
          statistical_review_required: res.draft.statistical_review_required,
        });
        setRecommendation(res.recommended_service);
      }
    }).catch(() => {});
  }, [sessionId]);

  const handleSave = async (e) => {
    e.preventDefault();
    const res = await growthApi.saveOnboarding({ session_id: sessionId, ...form });
    setRecommendation(res.recommended_service);
    setSavedNotice('Progress saved! You can return anytime to continue.');
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 sm:px-6 space-y-6">
      <div className="text-center space-y-2">
        <div className="inline-flex items-center space-x-1.5 bg-brand-50 text-brand-700 px-3 py-1 rounded-full text-xs font-bold">
          <Compass className="w-3.5 h-3.5" />
          <span>Guided Service Recommendation</span>
        </div>
        <h1 className="text-3xl font-bold text-slate-900">Find the Right Marginly Track</h1>
        <p className="text-xs text-slate-500">Save your progress and review transparent pricing before creating an order.</p>
      </div>

      <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs">
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block font-semibold uppercase text-slate-600 mb-1">Manuscript Type</label>
            <select value={form.manuscript_type} onChange={(e) => setForm({ ...form, manuscript_type: e.target.value })} className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5">
              <option value="article">Research Article</option>
              <option value="journal_paper">Journal Paper</option>
              <option value="thesis">Thesis / Dissertation</option>
              <option value="project">Research Project</option>
            </select>
          </div>
          <div>
            <label className="block font-semibold uppercase text-slate-600 mb-1">Approximate Word Count</label>
            <input type="number" value={form.word_count} onChange={(e) => setForm({ ...form, word_count: parseInt(e.target.value, 10) || 0 })} className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="block font-semibold uppercase text-slate-600 mb-1">Target Journal (Optional)</label>
            <input type="text" value={form.target_journal} onChange={(e) => setForm({ ...form, target_journal: e.target.value })} placeholder="e.g. IEEE Access" className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
          <div>
            <label className="block font-semibold uppercase text-slate-600 mb-1">Target Deadline</label>
            <input type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
        </div>

        <div className="flex flex-wrap gap-4 pt-1">
          <label className="flex items-center space-x-2">
            <input type="checkbox" checked={form.formatting_required} onChange={(e) => setForm({ ...form, formatting_required: e.target.checked })} />
            <span>Need 2-column journal template formatting</span>
          </label>
          <label className="flex items-center space-x-2">
            <input type="checkbox" checked={form.statistical_review_required} onChange={(e) => setForm({ ...form, statistical_review_required: e.target.checked })} />
            <span>Need statistical reporting review</span>
          </label>
        </div>

        <button type="submit" className="px-5 py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-bold rounded-xl">
          Save & Get Recommendation
        </button>
        {savedNotice && <p className="text-emerald-700 font-semibold">{savedNotice}</p>}
      </form>

      {recommendation && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-6 space-y-3">
          <div className="flex items-center space-x-2 text-emerald-900 font-bold text-base">
            <CheckCircle2 className="w-5 h-5 text-emerald-600" />
            <span>Recommended: {recommendation.label}</span>
          </div>
          <p className="text-xs text-emerald-800">
            Pricing: {recommendation.price_inr ? `₹${recommendation.price_inr.toLocaleString()} INR` : 'Custom quote after review'} — {recommendation.pricing_note}
          </p>
          <Link to="/new-request" className="inline-block px-4 py-2 bg-emerald-700 text-white text-xs font-bold rounded-lg">
            Proceed to Submission Form
          </Link>
        </div>
      )}
    </div>
  );
};

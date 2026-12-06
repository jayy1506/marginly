import React, { useState } from 'react';
import { growthApi } from '../api/growth';
import { Building2, CheckCircle2 } from 'lucide-react';

export const Institutional = () => {
  const [form, setForm] = useState({
    institution_name: '',
    department: '',
    contact_name: '',
    contact_email: '',
    estimated_volume: 10,
    requested_services: 'Journal formatting & language editing',
    notes: '',
  });
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    await growthApi.submitInstitutional(form);
    setSubmitted(true);
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-10 space-y-6">
      <div className="text-center space-y-2">
        <div className="inline-flex items-center space-x-1.5 bg-purple-50 text-purple-700 px-3 py-1 rounded-full text-xs font-bold">
          <Building2 className="w-3.5 h-3.5" />
          <span>Universities & Research Departments</span>
        </div>
        <h1 className="text-3xl font-bold text-slate-900">Institutional Editorial Support</h1>
        <p className="text-xs sm:text-sm text-slate-500">Request a custom departmental quotation for bulk manuscript editing and formatting.</p>
      </div>

      {submitted ? (
        <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-8 text-center space-y-2">
          <CheckCircle2 className="w-8 h-8 text-emerald-600 mx-auto" />
          <h2 className="text-base font-bold text-emerald-900">Institutional Enquiry Received</h2>
          <p className="text-xs text-emerald-800">Our team will review your department volume and prepare a custom quotation.</p>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 text-xs">
          <div className="grid sm:grid-cols-2 gap-4">
            <input required placeholder="Institution / University Name *" value={form.institution_name} onChange={(e) => setForm({ ...form, institution_name: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
            <input required placeholder="Department / Lab *" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <input required placeholder="Contact Person *" value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
            <input required type="email" placeholder="Official Email *" value={form.contact_email} onChange={(e) => setForm({ ...form, contact_email: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <input required type="number" min="1" placeholder="Estimated Manuscripts / Year" value={form.estimated_volume} onChange={(e) => setForm({ ...form, estimated_volume: parseInt(e.target.value, 10) || 1 })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
            <input required placeholder="Requested Services" value={form.requested_services} onChange={(e) => setForm({ ...form, requested_services: e.target.value })} className="bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          </div>
          <textarea rows={3} placeholder="Additional requirements or timeline notes..." value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="w-full bg-slate-50 border border-slate-300 rounded-lg p-2.5" />
          <button type="submit" className="px-6 py-2.5 bg-purple-700 hover:bg-purple-800 text-white font-bold rounded-xl">Submit Institutional Enquiry</button>
        </form>
      )}
    </div>
  );
};

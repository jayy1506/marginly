import React from 'react';
import { ShieldCheck, CheckCircle2, XCircle } from 'lucide-react';

export const AcademicIntegrity = () => {
  return (
    <div className="max-w-4xl mx-auto px-4 py-12 sm:px-6 space-y-6 text-slate-700 text-xs sm:text-sm leading-relaxed">
      <div className="border-b border-slate-200 pb-4">
        <div className="inline-flex items-center space-x-1.5 px-3 py-1 bg-brand-50 text-brand-700 rounded-full text-xs font-bold mb-2">
          <ShieldCheck className="w-4 h-4 text-brand-600" />
          <span>Ethics & Professional Standard</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
          Academic Integrity Statement
        </h1>
        <p className="text-xs text-slate-400 mt-1">Core Ethics Policy of Marginly</p>
      </div>

      <p className="text-sm font-medium text-slate-800 leading-relaxed">
        Marginly is committed to upholding the highest standards of international academic integrity, research ethics, and publication transparency. Our mission is to support researchers, postgraduate students, and independent scholars in effectively communicating their own intellectual work.
      </p>

      <div className="grid md:grid-cols-2 gap-4 my-6">
        <div className="p-5 bg-emerald-50 border border-emerald-200 rounded-xl space-y-2">
          <h3 className="text-sm font-bold text-emerald-900 flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Permitted Editorial Support</span>
          </h3>
          <ul className="text-xs text-emerald-800 space-y-1.5 list-disc list-inside">
            <li>Language, syntax, punctuation, and grammar proofreading</li>
            <li>Journal template, margin, and typography formatting</li>
            <li>Citation style compliance (APA, IEEE, Harvard, MLA, etc.)</li>
            <li>Methodological consistency and clarity feedback</li>
            <li>Statistical data visualization formatting</li>
          </ul>
        </div>

        <div className="p-5 bg-red-50 border border-red-200 rounded-xl space-y-2">
          <h3 className="text-sm font-bold text-red-900 flex items-center space-x-2">
            <XCircle className="w-4 h-4 text-red-600" />
            <span>Prohibited Ghostwriting Services</span>
          </h3>
          <ul className="text-xs text-red-800 space-y-1.5 list-disc list-inside">
            <li>Writing manuscripts, thesis chapters, or essays on behalf of users</li>
            <li>Fabricating, altering, or falsifying research data</li>
            <li>Plagiarism insertion or bypassing institutional scan software</li>
            <li>Surrogate examination or academic assignment completion</li>
          </ul>
        </div>
      </div>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">Mandatory Author Confirmation</h2>
        <p>
          Every manuscript submitted through Marginly requires the author to check a mandatory affirmation:
        </p>
        <blockquote className="p-3 bg-slate-100 border-l-4 border-brand-600 rounded-r-lg text-slate-800 font-semibold italic text-xs">
          "I confirm this is my own original work and I will use Marginly's help only for editing, formatting, analysis and feedback."
        </blockquote>
        <p>
          Submissions without this confirmation are strictly blocked by our system.
        </p>
      </section>

      <section className="space-y-2 border-t border-slate-100 pt-4">
        <h2 className="text-base font-bold text-slate-900">Inquiries on Academic Ethics</h2>
        <p>
          To consult our editorial committee on ethical compliance, please email: <strong className="text-slate-900">support@marginly.com</strong>
        </p>
      </section>
    </div>
  );
};

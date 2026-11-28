import React from 'react';
import { Link } from 'react-router-dom';
import { Shield } from 'lucide-react';

export const Terms = () => {
  return (
    <div className="max-w-4xl mx-auto px-4 py-12 sm:px-6 space-y-6 text-slate-700 text-xs sm:text-sm leading-relaxed">
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">Terms of Service</h1>
        <p className="text-xs text-slate-400 mt-1">Last Updated: November 2026</p>
      </div>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">1. Agreement to Terms</h2>
        <p>
          By accessing and using Marginly ("we", "our", or "the Service"), you agree to be bound by these Terms of Service. If you disagree with any part of these terms, you must not use our service.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">2. Scope of Services</h2>
        <p>
          Marginly provides professional language proofreading, citation formatting, journal template compliance, data presentation review, and constructive editorial feedback for academic manuscripts, research articles, theses, dissertations, and project reports created by the authors themselves.
        </p>
        <p className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-900 font-medium">
          Marginly is NOT an essay mill or ghostwriting service. We do not write papers, complete assignments, fabricate data, or engage in academic dishonesty. Every author must confirm original authorship before submitting work.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">3. User Responsibilities & Original Work</h2>
        <p>
          You warrant that all research, text, figures, and materials submitted to Marginly are your own original creation or that you possess all necessary rights and permissions to submit them. You agree to use Marginly's editorial suggestions strictly in accordance with your university or journal's academic ethics policies.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">4. Payment, Quotes & Gated Deliverables</h2>
        <p>
          Editorial fees are fixed for Research Articles (₹1,000) and Journal Papers (₹3,000), or quoted individually based on complexity for Theses and Project Reports. Payments are conducted via direct manual UPI transfer with 12-digit UTR submission. Deliverables are unlocked only upon administrative verification of payment. First-page preview watermarks must not be altered.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">5. Limitation of Liability</h2>
        <p>
          Marginly aims for the highest standards of editorial precision; however, publication acceptance, peer review decisions, and academic grading remain solely at the discretion of target journals, conference chairs, and academic committees. Marginly shall not be liable for any indirect, incidental, or consequential damages.
        </p>
      </section>

      <section className="space-y-2 border-t border-slate-100 pt-4">
        <h2 className="text-base font-bold text-slate-900">6. Business & Support Inquiries</h2>
        <p>
          For queries regarding these terms, reach our academic support desk at: <strong className="text-slate-900">support@marginly.com</strong>
        </p>
        <p className="text-xs text-slate-400">Business Entity: Marginly Academic Editorial Services</p>
      </section>
    </div>
  );
};

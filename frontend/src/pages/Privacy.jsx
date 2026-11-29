import React from 'react';

export const Privacy = () => {
  return (
    <div className="max-w-4xl mx-auto px-4 py-12 sm:px-6 space-y-6 text-slate-700 text-xs sm:text-sm leading-relaxed">
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">Privacy Policy</h1>
        <p className="text-xs text-slate-400 mt-1">Last Updated: November 2026</p>
      </div>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">1. Double-Blind Confidentiality</h2>
        <p>
          Marginly is built upon strict research confidentiality and double-blind protection. Your raw research data, figures, notes, code, and institutional affiliations are stored privately and accessible only to assigned academic specialists. We never share, sell, distribute, or publicly index your unpublished work.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">2. Information We Collect</h2>
        <ul className="list-disc list-inside space-y-1 pl-2">
          <li><strong>Identity Data:</strong> Name, email address, and account identifier.</li>
          <li><strong>Research Submission Data:</strong> Source files (.pdf, .docx, .xlsx, .csv), research discipline, journal requirements.</li>
          <li><strong>Financial & Transaction Data:</strong> 12-digit UPI UTR reference number, amount paid, and optional transaction screenshots. We do NOT collect or store credit card numbers or bank passwords.</li>
        </ul>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">3. File Storage & Security</h2>
        <p>
          Uploaded research files are protected using randomized identifiers and strict access controls. No public URLs exist for author source files or final deliverables. Access to full deliverables is granted exclusively via short-lived, cryptographically signed URLs (valid for 5 minutes).
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">4. Anonymity & Masking</h2>
        <p>
          To maintain impartial, bias-free reviews, our academic team communicates with authors anonymously under the collective identifier <em>"Marginly Academic Team"</em>. Personal identities of staff and reviewers are never exposed in API responses or user interfaces.
        </p>
      </section>

      <section className="space-y-2 border-t border-slate-100 pt-4">
        <h2 className="text-base font-bold text-slate-900">5. Contact Our Data Protection Officer</h2>
        <p>
          To request data deletion or review your records, please email: <strong className="text-slate-900">support@marginly.com</strong>
        </p>
      </section>
    </div>
  );
};

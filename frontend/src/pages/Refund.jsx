import React from 'react';

export const Refund = () => {
  return (
    <div className="max-w-4xl mx-auto px-4 py-12 sm:px-6 space-y-6 text-slate-700 text-xs sm:text-sm leading-relaxed">
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">Refund & Cancellation Policy</h1>
        <p className="text-xs text-slate-400 mt-1">Last Updated: November 2026</p>
      </div>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">1. Transparent Payment Model</h2>
        <p>
          At Marginly, payment is required only <strong>after</strong> our academic team has processed your research work and prepared your publication-ready deliverables in the "Ready" stage. You are provided with a watermarked first-page preview to verify quality prior to issuing any payment.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">2. Cancellation Prior to Payment</h2>
        <p>
          You may cancel your submission at any time while it is in the <em>Submitted</em>, <em>Approved</em>, or <em>Quoted</em> status without incurring any financial fee or obligation.
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">3. Refunds After Payment Verification</h2>
        <p>
          Because our services involve customized intellectual effort and immediate digital deliverable unlocking, refunds are evaluated on a case-by-case basis under the following criteria:
        </p>
        <ul className="list-disc list-inside space-y-1 pl-2">
          <li><strong>Delivery Delay:</strong> If we fail to deliver within the agreed turnaround timeframe without prior author consultation.</li>
          <li><strong>Formatting Discrepancy:</strong> If the delivered formatting demonstrably deviates from the instructions provided at submission.</li>
        </ul>
      </section>

      <section className="space-y-2">
        <h2 className="text-base font-bold text-slate-900">4. Free Editorial Revisions</h2>
        <p>
          If you have questions or require minor adjustments to the delivered formatting or edits, we offer a complimentary 7-day revision window through the direct editorial discussion thread on your request page.
        </p>
      </section>

      <section className="space-y-2 border-t border-slate-100 pt-4">
        <h2 className="text-base font-bold text-slate-900">5. Initiating a Refund Request</h2>
        <p>
          To request a refund, submit your Order Reference ID and payment UTR to <strong className="text-slate-900">support@marginly.com</strong> within 7 calendar days of delivery.
        </p>
      </section>
    </div>
  );
};

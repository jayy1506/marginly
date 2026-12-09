import React from 'react';
import { BookOpen, ShieldCheck, FileCheck2, Receipt } from 'lucide-react';
import { Link } from 'react-router-dom';

export const AuthBrandPanel = () => {
  return (
    <aside className="bg-slate-900 text-white flex flex-col justify-between p-6 sm:p-10 lg:p-14 lg:min-h-full">
      <div className="space-y-8">
        {/* Brand Header */}
        <Link to="/" className="inline-flex items-center space-x-2.5 focus:outline-none focus:ring-2 focus:ring-brand-400 rounded-lg">
          <div className="w-10 h-10 rounded-xl bg-brand-600 border border-brand-400/30 flex items-center justify-center text-white shadow-md shadow-brand-500/20">
            <BookOpen className="w-5 h-5" />
          </div>
          <span className="font-display text-2xl font-bold tracking-tight text-white">
            Margin<span className="text-brand-400">ly</span>
          </span>
        </Link>

        {/* Desktop Editorial Illustration & Value Proposition */}
        <div className="hidden lg:block space-y-6 pt-4">
          <div className="bg-slate-800/80 border border-slate-700/80 rounded-2xl p-6">
            <svg
              viewBox="0 0 360 150"
              className="w-full h-36"
              role="img"
              aria-label="Academic manuscript editorial review illustration"
            >
              <rect x="20" y="14" width="210" height="122" rx="10" fill="#FFFFFF" fillOpacity="0.96" />
              <rect x="38" y="32" width="110" height="8" rx="4" fill="#0F172A" />
              <rect x="38" y="48" width="168" height="5" rx="2.5" fill="#CBD5E1" />
              <rect x="38" y="60" width="154" height="5" rx="2.5" fill="#CBD5E1" />
              <rect x="38" y="72" width="164" height="5" rx="2.5" fill="#CBD5E1" />
              <rect x="38" y="90" width="84" height="5" rx="2.5" fill="#0070C7" fillOpacity="0.7" />
              <rect x="38" y="102" width="142" height="5" rx="2.5" fill="#CBD5E1" />
              <rect x="38" y="114" width="120" height="5" rx="2.5" fill="#CBD5E1" />
              <rect x="210" y="36" width="130" height="78" rx="10" fill="#0070C7" stroke="#7CC7FB" strokeOpacity="0.45" />
              <circle cx="232" cy="58" r="10" fill="#BAE0FD" fillOpacity="0.28" />
              <path d="M227 58l3.5 3.5 6.5-6.5" stroke="#BAE0FD" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
              <rect x="250" y="54" width="72" height="6" rx="3" fill="#F0F7FF" />
              <rect x="224" y="78" width="98" height="5" rx="2.5" fill="#BAE0FD" fillOpacity="0.75" />
              <rect x="224" y="90" width="76" height="5" rx="2.5" fill="#BAE0FD" fillOpacity="0.5" />
            </svg>
          </div>

          <div className="space-y-3">
            <h1 className="font-display text-3xl font-bold tracking-tight text-white leading-snug">
              Your research deserves precision.
            </h1>
            <p className="text-sm text-slate-300 leading-relaxed max-w-md">
              Marginly provides confidential academic manuscript editing, journal template formatting, statistical reporting checks, and structured editorial review for independent scholars.
            </p>
          </div>

          <ul className="space-y-3.5 pt-2 text-sm text-slate-200">
            <li className="flex items-start space-x-3">
              <ShieldCheck className="w-5 h-5 text-brand-400 flex-shrink-0 mt-0.5" />
              <span>Confidential manuscript handling with private, server-gated storage</span>
            </li>
            <li className="flex items-start space-x-3">
              <FileCheck2 className="w-5 h-5 text-brand-400 flex-shrink-0 mt-0.5" />
              <span>Double-blind editorial review and journal-ready formatting</span>
            </li>
            <li className="flex items-start space-x-3">
              <Receipt className="w-5 h-5 text-brand-400 flex-shrink-0 mt-0.5" />
              <span>Transparent fixed-track and upfront custom quotation pricing</span>
            </li>
          </ul>
        </div>

        {/* Compact Mobile Summary */}
        <p className="lg:hidden text-xs text-slate-300 leading-relaxed">
          Your research deserves precision — confidential academic manuscript editing, formatting, and transparent pricing.
        </p>
      </div>

      <div className="hidden lg:block pt-8 border-t border-slate-800 text-xs text-slate-400">
        Marginly Academic Editorial Platform • Double-Blind Confidentiality
      </div>
    </aside>
  );
};

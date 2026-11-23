import React from 'react';
import { Link } from 'react-router-dom';
import { FileText, GraduationCap, BarChart2, CheckCircle2, ShieldCheck, Clock, Award } from 'lucide-react';

export const Home = () => {
  return (
    <div className="min-h-screen bg-slate-50">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-white border-b border-slate-200 py-16 sm:py-24">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center space-x-2 bg-brand-50 border border-brand-200 text-brand-700 px-3.5 py-1.5 rounded-full text-xs font-semibold uppercase tracking-wider mb-6">
            <Award className="w-4 h-4 text-brand-600" />
            <span>Confidential Academic & Editorial Support</span>
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-slate-900 tracking-tight max-w-4xl mx-auto leading-tight">
            Elevate Your Research with Peer-Standard Feedback
          </h1>
          <p className="mt-6 text-lg sm:text-xl text-slate-600 max-w-2xl mx-auto leading-relaxed">
            ScholarDesk offers comprehensive academic proofreading, structural editing, journal formatting, and peer review for independent scholars and postgraduate researchers.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row justify-center gap-4">
            <Link
              to="/new-request"
              className="inline-flex items-center justify-center px-6 py-3.5 rounded-xl bg-brand-600 text-white font-semibold text-base shadow-md hover:bg-brand-700 transition"
            >
              Submit Your Work for Review
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center justify-center px-6 py-3.5 rounded-xl bg-slate-100 text-slate-700 font-semibold text-base hover:bg-slate-200 transition"
            >
              Sign In to Your Dashboard
            </Link>
          </div>
          
          <div className="mt-12 flex flex-wrap justify-center items-center gap-8 text-xs font-medium text-slate-500">
            <span className="flex items-center space-x-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span>Strict Double-Blind Anonymity</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />
              <span>Plagiarism & Ethics Compliance</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <Clock className="w-4 h-4 text-emerald-600" />
              <span>Rigorous Turnaround Time</span>
            </span>
          </div>
        </div>
      </section>

      {/* Services Grid */}
      <section className="py-16 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-slate-900">Our Core Review Tracks</h2>
          <p className="text-slate-600 mt-2">Tailored review and technical formatting for every stage of your scholarship</p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {/* Article */}
          <div className="bg-white rounded-2xl p-8 border border-slate-200 shadow-sm hover:shadow-md transition flex flex-col justify-between">
            <div>
              <div className="w-12 h-12 rounded-xl bg-blue-100 text-blue-600 flex items-center justify-center mb-6">
                <FileText className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-slate-900">Research Article</h3>
              <p className="text-slate-600 text-sm mt-3 leading-relaxed">
                Peer review, grammar overhaul, citation cross-checking, and layout formatting for journal and conference paper submissions.
              </p>
              <div className="mt-6 pt-6 border-t border-slate-100">
                <span className="text-xs font-semibold uppercase text-slate-500">Standard Tier</span>
                <p className="text-2xl font-black text-slate-900 mt-1">₹1,000 <span className="text-xs font-normal text-slate-500">fixed fee</span></p>
              </div>
            </div>
            <Link
              to="/new-request?type=article"
              className="mt-8 block text-center py-2.5 px-4 rounded-lg bg-brand-50 text-brand-700 hover:bg-brand-100 font-semibold text-sm transition"
            >
              Submit Article
            </Link>
          </div>

          {/* Thesis */}
          <div className="bg-white rounded-2xl p-8 border-2 border-brand-500 shadow-lg relative flex flex-col justify-between">
            <div className="absolute -top-3.5 right-6 bg-brand-600 text-white text-[11px] font-bold px-3 py-1 rounded-full uppercase tracking-wider">
              Most Thorough
            </div>
            <div>
              <div className="w-12 h-12 rounded-xl bg-purple-100 text-purple-600 flex items-center justify-center mb-6">
                <GraduationCap className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-slate-900">Dissertation & Thesis</h3>
              <p className="text-slate-600 text-sm mt-3 leading-relaxed">
                Comprehensive chapter-by-chapter structural editing, university guideline adherence, methodology checks, and reference styling.
              </p>
              <div className="mt-6 pt-6 border-t border-slate-100">
                <span className="text-xs font-semibold uppercase text-slate-500">Custom Evaluation</span>
                <p className="text-xl font-bold text-slate-800 mt-1">Set after review <span className="text-xs font-normal text-slate-500">(based on page count)</span></p>
              </div>
            </div>
            <Link
              to="/new-request?type=thesis"
              className="mt-8 block text-center py-2.5 px-4 rounded-lg bg-brand-600 text-white hover:bg-brand-700 font-semibold text-sm transition shadow-sm"
            >
              Request Thesis Review
            </Link>
          </div>

          {/* Project */}
          <div className="bg-white rounded-2xl p-8 border border-slate-200 shadow-sm hover:shadow-md transition flex flex-col justify-between">
            <div>
              <div className="w-12 h-12 rounded-xl bg-emerald-100 text-emerald-600 flex items-center justify-center mb-6">
                <BarChart2 className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold text-slate-900">Research Project / Report</h3>
              <p className="text-slate-600 text-sm mt-3 leading-relaxed">
                Data presentation review, statistical summary formatting, chart enhancement, and executive reporting for technical grants and studies.
              </p>
              <div className="mt-6 pt-6 border-t border-slate-100">
                <span className="text-xs font-semibold uppercase text-slate-500">Project Scoped</span>
                <p className="text-xl font-bold text-slate-800 mt-1">Set after review <span className="text-xs font-normal text-slate-500">(per complexity)</span></p>
              </div>
            </div>
            <Link
              to="/new-request?type=project"
              className="mt-8 block text-center py-2.5 px-4 rounded-lg bg-brand-50 text-brand-700 hover:bg-brand-100 font-semibold text-sm transition"
            >
              Submit Project Details
            </Link>
          </div>
        </div>
      </section>

      {/* Trust & Academic Ethics Banner */}
      <section className="bg-slate-900 text-white py-12">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <h3 className="text-xl font-semibold">Strict Academic Integrity Commitment</h3>
          <p className="mt-3 text-slate-400 text-sm leading-relaxed">
            ScholarDesk operates strictly as an editorial and critical advisory service. We do not engage in ghostwriting or contract cheating. All submissions must be original works written by the author.
          </p>
        </div>
      </section>
    </div>
  );
};

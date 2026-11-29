import React from 'react';
import { Link } from 'react-router-dom';
import { 
  FileText, 
  BookOpen, 
  GraduationCap, 
  BarChart2, 
  CheckCircle2, 
  ShieldCheck, 
  Clock, 
  Award, 
  ArrowRight
} from 'lucide-react';

export const Home = () => {
  return (
    <div className="min-h-screen bg-slate-50">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-white border-b border-slate-200 py-16 sm:py-24">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center space-x-2 bg-brand-50 border border-brand-200 text-brand-700 px-3.5 py-1.5 rounded-full text-xs font-semibold uppercase tracking-wider mb-6">
            <Award className="w-4 h-4 text-brand-600" />
            <span>Research-to-Publication Drafting & Technical Formatting</span>
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-slate-900 tracking-tight max-w-4xl mx-auto leading-tight">
            Turn Your Raw Research into Publication-Ready Work with <span className="text-brand-600">Marginly</span>
          </h1>
          <p className="mt-6 text-base sm:text-lg text-slate-600 max-w-2xl mx-auto leading-relaxed">
            You bring the raw research data, lab findings, and project notes. Our academic team drafts, structures, analyzes, and formats them into publication-grade Articles, Journal Papers, Theses, and Technical Reports. Ready within ~24 hours.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row justify-center gap-4">
            <Link
              to="/new-request"
              className="inline-flex items-center justify-center px-6 py-3.5 rounded-xl bg-brand-600 text-white font-semibold text-sm shadow-md hover:bg-brand-700 transition space-x-2"
            >
              <span>Submit Your Research Work</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center justify-center px-6 py-3.5 rounded-xl bg-slate-100 text-slate-700 font-semibold text-sm hover:bg-slate-200 transition"
            >
              Sign In to Researcher Portal
            </Link>
          </div>
          
          <div className="mt-12 flex flex-wrap justify-center items-center gap-6 text-xs font-semibold text-slate-500">
            <span className="flex items-center space-x-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span>Strict Confidentiality & IP Protection</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <Clock className="w-4 h-4 text-emerald-600" />
              <span>Turnaround in ~24 Hours</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />
              <span>100% Author-Owned Research</span>
            </span>
          </div>
        </div>
      </section>

      {/* 4 Service Tracks & Pricing */}
      <section className="py-16 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-12">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">Publication Creation Tracks</h2>
          <p className="text-xs sm:text-sm text-slate-500 mt-2">Submit your raw research materials and get publication-ready deliverables</p>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {/* Track 1: Article */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col justify-between shadow-sm hover:shadow-md transition">
            <div>
              <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center mb-4">
                <FileText className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900">Research Article</h3>
              <p className="text-2xl font-black text-brand-600 mt-1">₹1,000</p>
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Fixed Creation Fee</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Full article drafting & structuring from your research notes</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Citation formatting & bibliography alignment (APA, IEEE, etc.)</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Ready within ~24 hours</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-blue-50 hover:bg-blue-100 text-blue-700 font-bold text-xs rounded-lg transition"
            >
              Order Article →
            </Link>
          </div>

          {/* Track 2: Journal Paper */}
          <div className="bg-white rounded-2xl border-2 border-brand-500 p-6 flex flex-col justify-between shadow-md relative">
            <span className="absolute -top-3 left-1/2 -translate-x-1/2 bg-brand-600 text-white text-[10px] uppercase font-bold tracking-wider px-3 py-0.5 rounded-full shadow-sm">
              Most Popular
            </span>
            <div>
              <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-4">
                <BookOpen className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900">Journal Paper</h3>
              <p className="text-2xl font-black text-brand-600 mt-1">₹3,000</p>
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Fixed Comprehensive Fee</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Full drafting & 2-column journal template formatting (IEEE/Springer)</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Abstract, methodology & literature synthesis from your findings</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Statistical charts, data tables & reference validation</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-lg shadow-sm transition"
            >
              Order Journal Paper →
            </Link>
          </div>

          {/* Track 3: Thesis */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col justify-between shadow-sm hover:shadow-md transition">
            <div>
              <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center mb-4">
                <GraduationCap className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900">Thesis & Dissertation</h3>
              <p className="text-xl font-bold text-purple-700 mt-1">Custom Quote</p>
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Set After Scope Review</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Master / Ph.D. thesis drafting & chapter synthesis</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>University guideline margin, layout & TOC formatting</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Data analysis & chapter compilation from lab results</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-purple-50 hover:bg-purple-100 text-purple-700 font-bold text-xs rounded-lg transition"
            >
              Request Thesis Package →
            </Link>
          </div>

          {/* Track 4: Project */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 flex flex-col justify-between shadow-sm hover:shadow-md transition">
            <div>
              <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-4">
                <BarChart2 className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-slate-900">Research Project</h3>
              <p className="text-xl font-bold text-emerald-700 mt-1">Custom Quote</p>
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Set After Scope Review</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Complete project documentation, reports & presentation slides</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Architecture diagrams, data visualization & tables</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>IEEE summary paper & executive documentation</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 font-bold text-xs rounded-lg transition"
            >
              Request Project Package →
            </Link>
          </div>
        </div>
      </section>

      {/* Academic Integrity Pledge Banner */}
      <section className="bg-slate-900 text-white py-12">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center space-y-4">
          <div className="w-10 h-10 rounded-full bg-slate-800 text-brand-400 flex items-center justify-center mx-auto">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight">Research Ownership & Integrity Commitment</h2>
          <p className="text-xs sm:text-sm text-slate-300 max-w-2xl mx-auto leading-relaxed">
            You retain 100% intellectual property ownership of your research, data, and discoveries. Marginly strictly structures, drafts, analyzes, and formats your authentic research materials into publication-ready deliverables.
          </p>
          <div className="pt-2">
            <Link
              to="/academic-integrity"
              className="text-xs text-brand-400 hover:text-brand-300 font-semibold underline"
            >
              Read our complete Academic Integrity Statement →
            </Link>
          </div>
        </div>
      </section>

      {/* Footer with Legal & Contact links */}
      <footer className="bg-white border-t border-slate-200 py-10">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 flex flex-col md:flex-row justify-between items-center gap-6 text-xs text-slate-500">
          <div>
            <span className="font-bold text-slate-900 text-sm">Margin<span className="text-brand-600">ly</span></span>
            <p className="mt-1">Confidential Research-to-Publication & Formatting Service.</p>
            <p className="mt-0.5">Support: <a href="mailto:support@marginly.com" className="text-brand-600 font-medium">support@marginly.com</a></p>
          </div>
          <div className="flex flex-wrap gap-6 font-medium">
            <Link to="/terms" className="hover:text-slate-900">Terms of Service</Link>
            <Link to="/privacy" className="hover:text-slate-900">Privacy Policy</Link>
            <Link to="/refund" className="hover:text-slate-900">Refund Policy</Link>
            <Link to="/academic-integrity" className="hover:text-slate-900">Academic Integrity</Link>
            <Link to="/contact" className="hover:text-slate-900">Contact</Link>
          </div>
        </div>
        <div className="max-w-6xl mx-auto px-4 sm:px-6 mt-6 pt-6 border-t border-slate-100 text-center text-[11px] text-slate-400">
          © {new Date().getFullYear()} Marginly. All rights reserved.
        </div>
      </footer>
    </div>
  );
};

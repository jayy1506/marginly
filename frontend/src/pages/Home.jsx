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
  ArrowRight,
  ShieldAlert,
  HelpCircle
} from 'lucide-react';

export const Home = () => {
  return (
    <div className="min-h-screen bg-slate-50">
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-white border-b border-slate-200 py-16 sm:py-24">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center space-x-2 bg-brand-50 border border-brand-200 text-brand-700 px-3.5 py-1.5 rounded-full text-xs font-semibold uppercase tracking-wider mb-6">
            <Award className="w-4 h-4 text-brand-600" />
            <span>Professional Manuscript Review & Technical Formatting</span>
          </div>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-slate-900 tracking-tight max-w-4xl mx-auto leading-tight">
            Elevate Your Research with <span className="text-brand-600">Marginly</span>
          </h1>
          <p className="mt-6 text-base sm:text-lg text-slate-600 max-w-2xl mx-auto leading-relaxed">
            Professional editing, formatting, data-analysis and review-feedback for research manuscripts written by researchers themselves. Ready within ~24 hours.
          </p>
          <div className="mt-8 flex flex-col sm:flex-row justify-center gap-4">
            <Link
              to="/new-request"
              className="inline-flex items-center justify-center px-6 py-3.5 rounded-xl bg-brand-600 text-white font-semibold text-sm shadow-md hover:bg-brand-700 transition space-x-2"
            >
              <span>Submit Manuscript for Review</span>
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
              <span>Strict Double-Blind Anonymity</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <Clock className="w-4 h-4 text-emerald-600" />
              <span>Turnaround in ~24 Hours</span>
            </span>
            <span className="flex items-center space-x-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600" />
              <span>Strict Academic Integrity Compliance</span>
            </span>
          </div>
        </div>
      </section>

      {/* 4 Service Tracks & Pricing */}
      <section className="py-16 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-12">
          <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">Manuscript Editorial Tracks</h2>
          <p className="text-xs sm:text-sm text-slate-500 mt-2">Transparent pricing and specialized review workflows</p>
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
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Fixed Editorial Fee</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Comprehensive language & grammar proofreading</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Citation style & bibliography check (APA, IEEE, etc.)</span>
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
              Submit Article →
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
                  <span>Rigorous journal template & 2-column compliance</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Abstract & methodology consistency audit</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Statistical review & reference cross-validation</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-lg shadow-sm transition"
            >
              Submit Journal Paper →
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
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Set After Review</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Master / Ph.D. full dissertation formatting</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>University guideline margin & layout verification</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Multi-chapter structural editorial review</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-purple-50 hover:bg-purple-100 text-purple-700 font-bold text-xs rounded-lg transition"
            >
              Request Thesis Review →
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
              <p className="text-[11px] text-slate-400 uppercase font-semibold">Set After Review</p>
              <ul className="mt-4 space-y-2 text-xs text-slate-600">
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Technical project reports and executive briefs</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Data visualization & tables enhancement</span>
                </li>
                <li className="flex items-start space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                  <span>Documentation consistency & formatting</span>
                </li>
              </ul>
            </div>
            <Link
              to="/new-request"
              className="mt-6 w-full text-center py-2 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 font-bold text-xs rounded-lg transition"
            >
              Request Project Review →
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
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight">Our Academic Integrity Commitment</h2>
          <p className="text-xs sm:text-sm text-slate-300 max-w-2xl mx-auto leading-relaxed">
            Marginly strictly provides editorial, formatting, and analytical feedback on work created by authors themselves. We strictly reject ghostwriting, academic fraud, or surrogate paper writing. Every author confirms original authorship before review.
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
            <p className="mt-1">Confidential Academic Editorial & Formatting Service.</p>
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

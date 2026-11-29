import React, { useState } from 'react';
import { Mail, MessageSquare, Clock, CheckCircle2, ShieldCheck } from 'lucide-react';

export const Contact = () => {
  const [submitted, setSubmitted] = useState(false);
  const [formData, setFormData] = useState({ name: '', email: '', message: '' });

  const handleSubmit = (e) => {
    e.preventDefault();
    setSubmitted(true);
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-12 sm:px-6 space-y-8">
      <div className="text-center max-w-xl mx-auto">
        <h1 className="text-3xl font-bold text-slate-900 tracking-tight">Contact Marginly</h1>
        <p className="text-xs sm:text-sm text-slate-500 mt-2">
          Have questions about creating your article, journal paper, thesis, or project package? Our academic support desk is here to help.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm space-y-6">
          <h2 className="text-base font-bold text-slate-900">Direct Support Channels</h2>
          
          <div className="space-y-4 text-xs">
            <div className="flex items-start space-x-3">
              <Mail className="w-5 h-5 text-brand-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-slate-800">Support Desk</p>
                <a href="mailto:support@marginly.com" className="text-brand-600 font-semibold hover:underline">
                  support@marginly.com
                </a>
                <p className="text-slate-400 mt-0.5">Average response time: &lt; 2 hours</p>
              </div>
            </div>

            <div className="flex items-start space-x-3">
              <Clock className="w-5 h-5 text-brand-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-slate-800">Operational Hours</p>
                <p className="text-slate-600">Monday – Saturday: 9:00 AM – 9:00 PM IST</p>
                <p className="text-slate-400 mt-0.5">Automated submission intake available 24/7</p>
              </div>
            </div>

            <div className="flex items-start space-x-3">
              <ShieldCheck className="w-5 h-5 text-brand-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-bold text-slate-800">Double-Blind Privacy</p>
                <p className="text-slate-600">All manuscript inquiries are held in strict confidence.</p>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm">
          {submitted ? (
            <div className="text-center py-8 space-y-3">
              <CheckCircle2 className="w-10 h-10 text-emerald-600 mx-auto" />
              <h3 className="text-base font-bold text-slate-900">Message Received</h3>
              <p className="text-xs text-slate-600">
                Thank you for contacting Marginly. An academic support editor will follow up at <strong>{formData.email}</strong> shortly.
              </p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <h2 className="text-base font-bold text-slate-900 mb-2">Send an Editorial Inquiry</h2>
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">Your Name</label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="Prof. / Dr. / Scholar Name"
                  className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">Email Address</label>
                <input
                  type="email"
                  required
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  placeholder="author@university.edu"
                  className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold uppercase text-slate-600 tracking-wider mb-1">Message / Question</label>
                <textarea
                  required
                  rows={4}
                  value={formData.message}
                  onChange={(e) => setFormData({ ...formData, message: e.target.value })}
                  placeholder="Describe your manuscript questions or requirements..."
                  className="w-full text-xs bg-slate-50 border border-slate-300 rounded-lg p-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <button
                type="submit"
                className="w-full py-2.5 bg-brand-600 hover:bg-brand-700 text-white font-bold text-xs rounded-lg shadow-sm transition"
              >
                Send Message
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};

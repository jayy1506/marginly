import React from 'react';
import { CheckCircle2, Clock, XCircle, CreditCard, PlayCircle, Send, Check } from 'lucide-react';

const STEPS = [
  { key: 'submitted', label: 'Submitted', icon: Clock },
  { key: 'accepted', label: 'Accepted', icon: CheckCircle2 },
  { key: 'price_set', label: 'Quote Ready', icon: CreditCard },
  { key: 'paid', label: 'Paid', icon: CheckCircle2 },
  { key: 'in_progress', label: 'In Progress', icon: PlayCircle },
  { key: 'delivered', label: 'Delivered', icon: Send },
  { key: 'completed', label: 'Completed', icon: Check },
];

export const StatusTracker = ({ status }) => {
  if (status === 'rejected') {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-center space-x-3 text-red-700">
        <XCircle className="w-6 h-6 flex-shrink-0 text-red-600" />
        <div>
          <h4 className="font-semibold text-sm">Submission Not Accepted</h4>
          <p className="text-xs text-red-600 mt-0.5">
            Our editorial board is unable to accept this manuscript at this time. Please check reviewer feedback below.
          </p>
        </div>
      </div>
    );
  }

  const getStepIndex = (st) => {
    switch (st) {
      case 'submitted': return 0;
      case 'accepted': return 1;
      case 'price_set': return 2;
      case 'paid': return 3;
      case 'in_progress': return 4;
      case 'delivered': return 5;
      case 'completed': return 6;
      default: return 0;
    }
  };

  const currentIndex = getStepIndex(status);

  return (
    <div className="w-full py-4">
      <div className="flex items-center justify-between relative">
        <div className="absolute top-1/2 left-0 right-0 h-1 bg-slate-200 -translate-y-1/2 z-0"></div>
        <div
          className="absolute top-1/2 left-0 h-1 bg-brand-600 -translate-y-1/2 z-0 transition-all duration-500"
          style={{ width: `${(currentIndex / (STEPS.length - 1)) * 100}%` }}
        ></div>

        {STEPS.map((step, idx) => {
          const isPassed = idx < currentIndex;
          const isCurrent = idx === currentIndex;
          const Icon = step.icon;

          return (
            <div key={step.key} className="relative z-10 flex flex-col items-center">
              <div
                className={`w-9 h-9 rounded-full flex items-center justify-center transition-all ${
                  isCurrent
                    ? 'bg-brand-600 text-white ring-4 ring-brand-100 shadow-md scale-110'
                    : isPassed
                    ? 'bg-brand-600 text-white shadow-sm'
                    : 'bg-white border-2 border-slate-300 text-slate-400'
                }`}
              >
                <Icon className="w-4 h-4" />
              </div>
              <span
                className={`text-[11px] font-medium mt-2 whitespace-nowrap ${
                  isCurrent
                    ? 'text-brand-700 font-bold'
                    : isPassed
                    ? 'text-slate-800'
                    : 'text-slate-400'
                }`}
              >
                {step.label}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

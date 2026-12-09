import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { adminApi } from '../api/admin';
import {
  ArrowLeft,
  UserCheck,
  Mail,
  FileText,
  ExternalLink,
  AlertCircle,
  Loader2,
  Calendar,
} from 'lucide-react';

export const AdminCustomerProfile = () => {
  const { customerId } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    adminApi
      .getCustomerProfile(customerId)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.response?.data?.detail || 'Failed to load customer profile.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [customerId]);

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto px-4 py-12 text-center text-slate-500 text-sm">
        <Loader2 className="w-6 h-6 animate-spin mx-auto mb-2 text-purple-600" />
        Loading customer profile...
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 space-y-4">
        <Link to="/admin" className="inline-flex items-center gap-1.5 text-xs font-semibold text-purple-700 hover:underline">
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Admin Dashboard
        </Link>
        <div role="alert" className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-800 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error || 'Customer not found.'}</span>
        </div>
      </div>
    );
  }

  const { customer, requests } = data;

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 sm:px-6 space-y-6">
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <Link to="/admin" className="hover:text-purple-700 font-semibold">Admin Dashboard</Link>
        <span>/</span>
        <span>Customers</span>
        <span>/</span>
        <span className="text-slate-900 font-semibold">{customer.name}</span>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900">{customer.name}</h1>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-purple-100 text-purple-800">
              ID #{customer.id}
            </span>
            {customer.email_verified && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                <UserCheck className="w-3 h-3" />
                Verified
              </span>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1">
              <Mail className="w-3.5 h-3.5" />
              {customer.email}
            </span>
            <span>Username: <strong className="font-mono text-slate-700">{customer.username}</strong></span>
            <span className="inline-flex items-center gap-1">
              <Calendar className="w-3.5 h-3.5" />
              Joined {new Date(customer.created_at).toLocaleDateString()}
            </span>
          </div>
        </div>
        <Link
          to="/admin"
          className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Admin Dashboard
        </Link>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-purple-600" />
            <h2 className="text-sm font-bold text-slate-900">Manuscript Requests ({requests.length})</h2>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-600">
            <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[10px]">
              <tr>
                <th className="px-4 py-3">Order Ref</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Service Track</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Payment</th>
                <th className="px-4 py-3">Payable Fee</th>
                <th className="px-4 py-3">Submitted</th>
                <th className="px-4 py-3 text-right">Workspace</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {requests.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-slate-400">
                    This customer has not submitted any manuscript requests yet.
                  </td>
                </tr>
              ) : (
                requests.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono font-bold text-slate-900">
                      #{r.id} ({r.order_ref})
                    </td>
                    <td className="px-4 py-3 font-semibold text-slate-900 max-w-xs truncate">{r.title}</td>
                    <td className="px-4 py-3 uppercase text-[10px] font-bold">{r.service_type.replace('_', ' ')}</td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-slate-100 text-slate-800">
                        {r.status.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-[11px]">{r.payment_status || 'unpaid'}</td>
                    <td className="px-4 py-3 font-bold text-slate-900">{r.price ? `₹${r.price}` : 'Pending Quote'}</td>
                    <td className="px-4 py-3 text-slate-400">{new Date(r.created_at).toLocaleDateString()}</td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        to={`/admin/customers/${customer.id}/requests/${r.id}`}
                        className="inline-flex items-center gap-1 px-3 py-1.5 bg-purple-700 hover:bg-purple-800 text-white rounded-lg text-[11px] font-bold"
                      >
                        <span>Open Workspace</span>
                        <ExternalLink className="w-3 h-3" />
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

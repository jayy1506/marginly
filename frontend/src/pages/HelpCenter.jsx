import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  ChevronDown,
  ChevronUp,
  CircleHelp,
  Send,
  RotateCw,
  CheckCircle2,
  AlertCircle,
  MessageSquare,
  Shield,
  BookOpen,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { commercialApi } from '../api/commercial';
import { requestsApi } from '../api/requests';
import { getApiErrorInfo } from '../lib/authErrors';
import { HELP_CATEGORIES, HELP_FAQS, TICKET_CATEGORIES } from '../data/helpData';

function parseTicketCategory(subject = '') {
  const match = subject.match(/^\[([^\]]+)\]\s*(.*)$/);
  if (match) {
    return { category: match[1], cleanSubject: match[2] };
  }
  return { category: 'General', cleanSubject: subject };
}

export const HelpCenter = () => {
  const { user, isAdmin } = useAuth();
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [openFaqId, setOpenFaqId] = useState('create-account');

  // Support ticket state
  const [tickets, setTickets] = useState([]);
  const [adminTickets, setAdminTickets] = useState([]);
  const [myRequests, setMyRequests] = useState([]);
  const [ticketsLoading, setTicketsLoading] = useState(Boolean(user));
  const [ticketsError, setTicketsError] = useState('');

  // Form state
  const [ticketCategory, setTicketCategory] = useState(TICKET_CATEGORIES[0]);
  const [subject, setSubject] = useState('');
  const [requestId, setRequestId] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');
  const [formSuccess, setFormSuccess] = useState('');

  // Admin reply state
  const [replyDrafts, setReplyDrafts] = useState({});
  const [replyingId, setReplyingId] = useState(null);

  const userId = user?.id;
  const fetchTicketsAndRequests = useCallback(async () => {
    if (!userId) {
      setTickets([]);
      setAdminTickets([]);
      setMyRequests([]);
      setTicketsLoading(false);
      return;
    }
    setTicketsLoading(true);
    setTicketsError('');
    try {
      const tasks = [commercialApi.listMyTickets(), requestsApi.getMyRequests()];
      if (isAdmin) {
        tasks.push(commercialApi.listTickets());
      }
      const [myTix, reqs, allTix] = await Promise.all(tasks);
      setTickets(myTix || []);
      setMyRequests(reqs || []);
      if (isAdmin) setAdminTickets(allTix || []);
    } catch (err) {
      setTicketsError(getApiErrorInfo(err, 'Failed to load support tickets.').message);
    } finally {
      setTicketsLoading(false);
    }
  }, [userId, isAdmin]);

  useEffect(() => {
    fetchTicketsAndRequests();
  }, [fetchTicketsAndRequests]);

  const filteredFaqs = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return HELP_FAQS.filter((item) => {
      const catMatch = selectedCategory === 'all' || item.category === selectedCategory;
      if (!catMatch) return false;
      if (!q) return true;
      return item.question.toLowerCase().includes(q) || item.answer.toLowerCase().includes(q);
    });
  }, [searchQuery, selectedCategory]);

  const handleTicketSubmit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setFormError('');
    setFormSuccess('');

    const cleanSubject = subject.trim();
    const cleanMsg = message.trim();
    if (cleanSubject.length < 3) {
      setFormError('Subject must be at least 3 characters.');
      return;
    }
    if (cleanMsg.length < 5) {
      setFormError('Description must be at least 5 characters.');
      return;
    }

    const fullSubject = `[${ticketCategory}] ${cleanSubject}`.slice(0, 200);
    setSubmitting(true);
    try {
      const created = await commercialApi.createTicket({
        subject: fullSubject,
        message: cleanMsg,
        request_id: requestId ? Number(requestId) : null,
      });
      setTickets((prev) => [created, ...prev]);
      if (isAdmin) setAdminTickets((prev) => [created, ...prev]);
      setSubject('');
      setMessage('');
      setRequestId('');
      setFormSuccess(`Support ticket #${created.id} submitted successfully.`);
    } catch (err) {
      setFormError(getApiErrorInfo(err, 'Failed to submit support ticket.').message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleAdminReply = async (ticketId) => {
    const draft = replyDrafts[ticketId] || { reply: '', status: 'replied' };
    const cleanReply = (draft.reply || '').trim();
    if (cleanReply.length < 2) return;
    setReplyingId(ticketId);
    try {
      const updated = await commercialApi.replyTicket(ticketId, {
        reply: cleanReply,
        status: draft.status || 'replied',
      });
      setAdminTickets((prev) => prev.map((t) => (t.id === ticketId ? updated : t)));
      setTickets((prev) => prev.map((t) => (t.id === ticketId ? updated : t)));
      setReplyDrafts((prev) => ({ ...prev, [ticketId]: { reply: '', status: updated.status } }));
    } catch (err) {
      setTicketsError(getApiErrorInfo(err, 'Failed to submit administrator reply.').message);
    } finally {
      setReplyingId(null);
    }
  };

  const statusBadge = (status) => {
    const map = {
      open: 'bg-amber-50 text-amber-800 border-amber-200',
      replied: 'bg-brand-50 text-brand-700 border-brand-200',
      resolved: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    };
    return (
      <span className={`inline-block text-[11px] font-semibold px-2.5 py-0.5 rounded-full border capitalize ${map[status] || 'bg-slate-100 text-slate-700 border-slate-200'}`}>
        {status}
      </span>
    );
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      {/* Header */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center space-x-2 text-xs font-semibold text-brand-600 uppercase tracking-wider mb-2">
              <CircleHelp className="w-4 h-4" />
              <span>Help &amp; Support Center</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
              How can we help you?
            </h1>
            <p className="text-sm text-slate-600 mt-1">
              Find answers, resolve issues, and get support throughout your manuscript journey.
            </p>
          </div>
          <Link
            to="/documentation"
            className="inline-flex items-center space-x-2 px-4 py-2.5 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-xs font-semibold text-slate-700 transition self-start"
          >
            <BookOpen className="w-4 h-4 text-brand-600" />
            <span>Browse Documentation</span>
          </Link>
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search help articles and FAQs (e.g., UTR, upload, preview, download, login)..."
            aria-label="Search help articles and FAQs"
            className="w-full pl-10 pr-4 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600 focus:bg-white transition"
          />
        </div>

        {/* Categories */}
        <div className="flex flex-wrap gap-2">
          {HELP_CATEGORIES.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => setSelectedCategory(cat.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition border ${
                selectedCategory === cat.id
                  ? 'bg-brand-600 text-white border-brand-600'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>
      </div>

      {/* FAQ Accordion */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">Frequently Asked Questions</h2>
          <span className="text-xs text-slate-500">{filteredFaqs.length} article{filteredFaqs.length === 1 ? '' : 's'}</span>
        </div>

        {filteredFaqs.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-sm text-slate-500">
            No help articles matched your search. Try another keyword or submit a support ticket below.
          </div>
        ) : (
          <div className="bg-white border border-slate-200 rounded-2xl divide-y divide-slate-100 shadow-sm overflow-hidden">
            {filteredFaqs.map((faq) => {
              const isOpen = openFaqId === faq.id;
              return (
                <div key={faq.id}>
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaqId(isOpen ? null : faq.id)}
                    className="w-full px-5 py-4 text-left flex items-center justify-between gap-4 hover:bg-slate-50/70 transition focus:outline-none focus:bg-slate-50"
                  >
                    <span className="text-sm font-semibold text-slate-900">{faq.question}</span>
                    {isOpen ? (
                      <ChevronUp className="w-4 h-4 text-slate-400 flex-shrink-0" />
                    ) : (
                      <ChevronDown className="w-4 h-4 text-slate-400 flex-shrink-0" />
                    )}
                  </button>
                  {isOpen && (
                    <div className="px-5 pb-4 text-sm text-slate-600 leading-relaxed">
                      {faq.answer}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Support Ticket Form & History */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Submit Ticket */}
        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Submit a Support Ticket</h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Need help with an order, payment, or technical issue? Send a ticket directly to our support team.
            </p>
          </div>

          {!user ? (
            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 space-y-3">
              <p>Please sign in to submit and track support tickets tied to your account.</p>
              <Link
                to="/login"
                className="inline-block px-4 py-2 bg-brand-600 text-white font-semibold rounded-lg hover:bg-brand-700 transition"
              >
                Sign in to Continue
              </Link>
            </div>
          ) : (
            <form onSubmit={handleTicketSubmit} className="space-y-3.5">
              {formError && (
                <div role="alert" className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-start gap-2">
                  <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                  <span>{formError}</span>
                </div>
              )}
              {formSuccess && (
                <div role="status" className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-start gap-2">
                  <CheckCircle2 className="w-4 h-4 flex-shrink-0 mt-0.5" />
                  <span>{formSuccess}</span>
                </div>
              )}

              <div>
                <label htmlFor="ticket-category" className="block text-xs font-semibold text-slate-700 mb-1">
                  Issue Category
                </label>
                <select
                  id="ticket-category"
                  value={ticketCategory}
                  onChange={(e) => setTicketCategory(e.target.value)}
                  className="w-full px-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600"
                >
                  {TICKET_CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="ticket-subject" className="block text-xs font-semibold text-slate-700 mb-1">
                  Subject *
                </label>
                <input
                  id="ticket-subject"
                  type="text"
                  required
                  minLength={3}
                  maxLength={160}
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Brief summary of your issue"
                  className="w-full px-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600"
                />
              </div>

              <div>
                <label htmlFor="ticket-request" className="block text-xs font-semibold text-slate-700 mb-1">
                  Related Manuscript Request (Optional)
                </label>
                <select
                  id="ticket-request"
                  value={requestId}
                  onChange={(e) => setRequestId(e.target.value)}
                  className="w-full px-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600"
                >
                  <option value="">None / General enquiry</option>
                  {myRequests.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.order_ref} — {r.title}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="ticket-message" className="block text-xs font-semibold text-slate-700 mb-1">
                  Description *
                </label>
                <textarea
                  id="ticket-message"
                  required
                  minLength={5}
                  maxLength={4000}
                  rows={4}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Describe what happened, including any error message or order reference..."
                  className="w-full px-3 py-2 text-sm bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600"
                />
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2.5 px-4 bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold rounded-xl shadow-sm transition flex items-center justify-center gap-2 disabled:opacity-55"
              >
                <Send className="w-4 h-4" />
                <span>{submitting ? 'Submitting...' : 'Submit Support Ticket'}</span>
              </button>
            </form>
          )}
        </div>

        {/* My Support Tickets */}
        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <MessageSquare className="w-5 h-5 text-brand-600" />
              <h2 className="text-lg font-bold text-slate-900">My Support Tickets</h2>
            </div>
            {user && (
              <button
                type="button"
                onClick={fetchTicketsAndRequests}
                className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:text-brand-600"
              >
                <RotateCw className="w-3.5 h-3.5" />
                <span>Refresh</span>
              </button>
            )}
          </div>

          {!user ? (
            <p className="text-sm text-slate-500 py-8 text-center">
              Sign in to view your support ticket history and administrator responses.
            </p>
          ) : ticketsLoading ? (
            <div className="space-y-3" aria-label="Loading support tickets">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-20 bg-slate-100 rounded-xl animate-pulse" />
              ))}
            </div>
          ) : ticketsError ? (
            <div role="alert" className="p-4 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700 flex items-center justify-between gap-3">
              <span>{ticketsError}</span>
              <button
                type="button"
                onClick={fetchTicketsAndRequests}
                className="px-2.5 py-1 border border-red-300 rounded-lg font-semibold hover:bg-red-100"
              >
                Retry
              </button>
            </div>
          ) : tickets.length === 0 ? (
            <div className="py-10 text-center text-sm text-slate-500 border border-dashed border-slate-200 rounded-xl">
              You have not submitted any support tickets yet.
            </div>
          ) : (
            <div className="space-y-3">
              {tickets.map((t) => {
                const { category, cleanSubject } = parseTicketCategory(t.subject);
                return (
                  <div key={t.id} className="p-4 border border-slate-200 rounded-xl space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="text-xs font-mono text-slate-400">#{t.id}</span>
                        <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                          {category}
                        </span>
                        <h3 className="text-sm font-bold text-slate-900 truncate">{cleanSubject}</h3>
                      </div>
                      {statusBadge(t.status)}
                    </div>
                    <p className="text-xs text-slate-600">{t.message}</p>
                    <p className="text-[11px] text-slate-400">
                      Created: {t.created_at ? new Date(t.created_at).toLocaleString() : 'Just now'}
                      {t.request_id ? ` • Request #${t.request_id}` : ''}
                    </p>
                    {t.admin_reply && (
                      <div className="mt-2 p-3 bg-brand-50/70 border border-brand-200 rounded-lg text-xs text-slate-800">
                        <span className="font-semibold text-brand-700 block mb-0.5">Administrator Response:</span>
                        {t.admin_reply}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* Admin Ticket Queue */}
      {isAdmin && (
        <section className="bg-white border border-purple-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-purple-700" />
            <h2 className="text-lg font-bold text-slate-900">Administrator Support Queue</h2>
          </div>

          {adminTickets.length === 0 ? (
            <p className="text-sm text-slate-500">No support tickets in the queue.</p>
          ) : (
            <div className="space-y-4">
              {adminTickets.map((t) => {
                const draft = replyDrafts[t.id] || { reply: '', status: 'replied' };
                return (
                  <div key={t.id} className="p-4 border border-slate-200 rounded-xl space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="text-xs font-mono text-slate-400 mr-2">#{t.id}</span>
                        <span className="text-sm font-bold text-slate-900">{t.subject}</span>
                      </div>
                      {statusBadge(t.status)}
                    </div>
                    <p className="text-xs text-slate-600">{t.message}</p>
                    {t.admin_reply && (
                      <p className="text-xs text-brand-700 bg-brand-50 p-2.5 rounded-lg">
                        <strong>Current Reply:</strong> {t.admin_reply}
                      </p>
                    )}
                    <div className="flex flex-col sm:flex-row gap-2">
                      <input
                        type="text"
                        value={draft.reply}
                        onChange={(e) =>
                          setReplyDrafts((prev) => ({
                            ...prev,
                            [t.id]: { ...draft, reply: e.target.value },
                          }))
                        }
                        placeholder="Write administrator reply..."
                        aria-label={`Reply to ticket ${t.id}`}
                        className="flex-1 px-3 py-1.5 text-xs border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/25"
                      />
                      <select
                        value={draft.status}
                        onChange={(e) =>
                          setReplyDrafts((prev) => ({
                            ...prev,
                            [t.id]: { ...draft, status: e.target.value },
                          }))
                        }
                        aria-label={`Status for ticket ${t.id}`}
                        className="px-2.5 py-1.5 text-xs border border-slate-200 rounded-lg bg-white"
                      >
                        <option value="replied">Replied</option>
                        <option value="resolved">Resolved</option>
                      </select>
                      <button
                        type="button"
                        disabled={replyingId === t.id}
                        aria-label={`Send reply to ticket ${t.id}`}
                        onClick={() => handleAdminReply(t.id)}
                        className="px-3 py-1.5 text-xs font-semibold bg-purple-700 hover:bg-purple-800 text-white rounded-lg disabled:opacity-55"
                      >
                        {replyingId === t.id ? 'Sending...' : 'Send Reply'}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}
    </div>
  );
};

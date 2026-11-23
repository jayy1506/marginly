import React, { useState } from 'react';
import { Send, Shield, User, Clock } from 'lucide-react';
import { requestsApi } from '../api/requests';

export const CommentThread = ({ requestId, comments = [], onCommentAdded }) => {
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!message.trim()) return;

    setSubmitting(true);
    setError('');
    try {
      const newComment = await requestsApi.addComment(requestId, message.trim());
      setMessage('');
      if (onCommentAdded) onCommentAdded(newComment);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to post message. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden flex flex-col h-[520px]">
      <div className="px-5 py-4 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Confidential Editorial Discussion</h3>
          <p className="text-xs text-slate-500">Direct message exchange with your assigned academic reviewers</p>
        </div>
        <div className="flex items-center space-x-1.5 bg-brand-50 border border-brand-200 text-brand-700 px-2.5 py-1 rounded-full text-[11px] font-semibold">
          <Shield className="w-3.5 h-3.5 text-brand-600" />
          <span>Double-Blind Anonymous</span>
        </div>
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 p-5 overflow-y-auto space-y-4 bg-slate-50/50">
        {comments.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-slate-400 py-12">
            <p className="text-sm">No messages yet.</p>
            <p className="text-xs mt-1">Ask questions or provide additional context regarding your submission.</p>
          </div>
        ) : (
          comments.map((comment) => (
            <div
              key={comment.id}
              className={`flex flex-col ${comment.is_staff ? 'items-start' : 'items-end'}`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 shadow-sm ${
                  comment.is_staff
                    ? 'bg-white border border-slate-200 text-slate-800 rounded-tl-none'
                    : 'bg-brand-600 text-white rounded-tr-none'
                }`}
              >
                <div className="flex items-center space-x-2 mb-1">
                  {comment.is_staff ? (
                    <span className="inline-flex items-center space-x-1 bg-purple-100 text-purple-800 text-[10px] font-bold px-1.5 py-0.5 rounded">
                      <Shield className="w-3 h-3" />
                      <span>{comment.author_name}</span>
                    </span>
                  ) : (
                    <span className="text-[11px] font-semibold text-brand-100 flex items-center space-x-1">
                      <User className="w-3 h-3" />
                      <span>{comment.author_name} (Author)</span>
                    </span>
                  )}
                  <span className={`text-[10px] ${comment.is_staff ? 'text-slate-400' : 'text-brand-200'}`}>
                    {new Date(comment.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
                <p className="text-xs sm:text-sm whitespace-pre-wrap leading-relaxed">{comment.message}</p>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Input box */}
      <div className="p-4 bg-white border-t border-slate-200">
        {error && <p className="text-xs text-red-500 mb-2">{error}</p>}
        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Type your message to the editorial team..."
            disabled={submitting}
            className="flex-1 text-sm bg-slate-50 border border-slate-300 rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:bg-white transition"
          />
          <button
            type="submit"
            disabled={submitting || !message.trim()}
            className="px-4 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white rounded-lg flex items-center space-x-1.5 text-sm font-medium transition shadow-sm"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
};

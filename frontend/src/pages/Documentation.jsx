import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  Search,
  ChevronRight,
  ChevronDown,
  ChevronLeft,
  Menu,
  X,
  CircleHelp,
  Shield,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { DOC_MODULES } from '../data/documentationData';

export const Documentation = () => {
  const { isAdmin } = useAuth();
  const [rawSearch, setRawSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [drawerOpen, setDrawerOpen] = useState(false);

  const visibleModules = useMemo(
    () => DOC_MODULES.filter((mod) => !mod.adminOnly || isAdmin),
    [isAdmin]
  );

  const allArticles = useMemo(
    () =>
      visibleModules.flatMap((mod) =>
        mod.articles.map((art) => ({ ...art, moduleId: mod.id, moduleTitle: mod.title }))
      ),
    [visibleModules]
  );

  const [expandedModules, setExpandedModules] = useState(() =>
    Object.fromEntries(DOC_MODULES.map((m) => [m.id, true]))
  );
  const [activeArticleId, setActiveArticleId] = useState(
    () => allArticles[0]?.id || 'intro-account'
  );

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(rawSearch.trim().toLowerCase()), 150);
    return () => clearTimeout(t);
  }, [rawSearch]);

  const filteredModules = useMemo(() => {
    if (!debouncedSearch) return visibleModules;
    return visibleModules
      .map((mod) => {
        const matchingArticles = mod.articles.filter(
          (art) =>
            art.title.toLowerCase().includes(debouncedSearch) ||
            art.summary.toLowerCase().includes(debouncedSearch) ||
            art.sections.some(
              (sec) =>
                sec.heading.toLowerCase().includes(debouncedSearch) ||
                sec.body.toLowerCase().includes(debouncedSearch)
            )
        );
        return { ...mod, articles: matchingArticles };
      })
      .filter((mod) => mod.articles.length > 0);
  }, [visibleModules, debouncedSearch]);

  const activeIndex = allArticles.findIndex((a) => a.id === activeArticleId);
  const currentArticle = allArticles[activeIndex >= 0 ? activeIndex : 0];
  const prevArticle = activeIndex > 0 ? allArticles[activeIndex - 1] : null;
  const nextArticle = activeIndex >= 0 && activeIndex < allArticles.length - 1 ? allArticles[activeIndex + 1] : null;

  const toggleModule = (modId) => {
    setExpandedModules((prev) => ({ ...prev, [modId]: !prev[modId] }));
  };

  const selectArticle = (articleId) => {
    setActiveArticleId(articleId);
    setDrawerOpen(false);
  };

  const renderSidebarContent = () => (
    <div className="space-y-4">
      <div className="relative">
        <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          type="search"
          value={rawSearch}
          onChange={(e) => setRawSearch(e.target.value)}
          placeholder="Search documentation..."
          aria-label="Search documentation"
          className="w-full pl-9 pr-3 py-2 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/25 focus:border-brand-600 focus:bg-white"
        />
      </div>

      <nav aria-label="Documentation navigation" className="space-y-2">
        {filteredModules.length === 0 ? (
          <p className="text-xs text-slate-500 px-2 py-4">No matching documentation sections.</p>
        ) : (
          filteredModules.map((mod) => {
            const isExpanded = Boolean(expandedModules[mod.id] || debouncedSearch);
            return (
              <div key={mod.id} className="space-y-1">
                <button
                  type="button"
                  aria-expanded={isExpanded}
                  onClick={() => toggleModule(mod.id)}
                  className="w-full flex items-center justify-between px-2.5 py-1.5 text-left text-xs font-bold text-slate-700 hover:text-brand-600 rounded-lg hover:bg-slate-50 transition"
                >
                  <span className="flex items-center gap-1.5 min-w-0">
                    {mod.adminOnly && <Shield className="w-3.5 h-3.5 text-purple-600 flex-shrink-0" />}
                    <span className="truncate">{mod.title}</span>
                  </span>
                  {isExpanded ? (
                    <ChevronDown className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                  ) : (
                    <ChevronRight className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
                  )}
                </button>

                {isExpanded && (
                  <div className="pl-3 space-y-1">
                    {mod.articles.map((art) => {
                      const active = currentArticle?.id === art.id;
                      return (
                        <button
                          key={art.id}
                          type="button"
                          onClick={() => selectArticle(art.id)}
                          className={`w-full text-left px-3 py-1.5 rounded-lg text-xs transition ${
                            active
                              ? 'bg-brand-50 text-brand-700 font-semibold border border-brand-200'
                              : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                          }`}
                        >
                          {art.title}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })
        )}
      </nav>
    </div>
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center space-x-2 text-xs font-semibold text-brand-600 uppercase tracking-wider mb-1.5">
            <BookOpen className="w-4 h-4" />
            <span>Documentation Portal</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
            Marginly Documentation
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Everything you need to manage your manuscripts, editorial services, and publication preparation.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start">
          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            className="lg:hidden inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-slate-50 text-xs font-semibold text-slate-700"
          >
            <Menu className="w-4 h-4" />
            <span>Browse Modules</span>
          </button>
          <Link
            to="/help"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 text-xs font-semibold text-slate-700 transition"
          >
            <CircleHelp className="w-4 h-4 text-brand-600" />
            <span>Help &amp; Support</span>
          </Link>
        </div>
      </div>

      {/* Mobile Navigation Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setDrawerOpen(false)} />
          <div className="relative w-80 max-w-[85vw] bg-white h-full p-5 shadow-xl overflow-y-auto z-10 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <span className="text-sm font-bold text-slate-900">Documentation Modules</span>
              <button
                type="button"
                aria-label="Close documentation menu"
                onClick={() => setDrawerOpen(false)}
                className="p-1 text-slate-400 hover:text-slate-700"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderSidebarContent()}
          </div>
        </div>
      )}

      {/* Main 3-Column Documentation Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Desktop Left Sidebar */}
        <aside className="hidden lg:block lg:col-span-3 bg-white border border-slate-200 rounded-2xl p-4 shadow-sm sticky top-20">
          {renderSidebarContent()}
        </aside>

        {/* Main Article Content */}
        <article className="lg:col-span-9 xl:col-span-7 bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-6">
          {currentArticle && (
            <>
              {/* Breadcrumb */}
              <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                <span>Documentation</span>
                <ChevronRight className="w-3.5 h-3.5" />
                <span>{currentArticle.moduleTitle}</span>
                <ChevronRight className="w-3.5 h-3.5" />
                <span className="text-slate-900 font-semibold">{currentArticle.title}</span>
              </nav>

              <header className="border-b border-slate-100 pb-4 space-y-1.5">
                <h2 className="text-xl sm:text-2xl font-bold text-slate-900">{currentArticle.title}</h2>
                <p className="text-sm text-slate-600">{currentArticle.summary}</p>
              </header>

              <div className="space-y-6">
                {currentArticle.sections.map((sec) => (
                  <section key={sec.id} id={sec.id} className="scroll-mt-24 space-y-2">
                    <h3 className="text-base font-bold text-slate-900">{sec.heading}</h3>
                    <p className="text-sm text-slate-600 leading-relaxed">{sec.body}</p>
                  </section>
                ))}
              </div>

              {/* Previous / Next Article Navigation */}
              <div className="pt-6 border-t border-slate-100 flex flex-col sm:flex-row justify-between gap-3">
                {prevArticle ? (
                  <button
                    type="button"
                    onClick={() => selectArticle(prevArticle.id)}
                    className="flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-left transition"
                  >
                    <ChevronLeft className="w-4 h-4 text-slate-400" />
                    <div>
                      <span className="block text-[10px] uppercase tracking-wider text-slate-400">Previous</span>
                      <span className="text-xs font-semibold text-slate-800">{prevArticle.title}</span>
                    </div>
                  </button>
                ) : (
                  <div />
                )}

                {nextArticle && (
                  <button
                    type="button"
                    onClick={() => selectArticle(nextArticle.id)}
                    className="flex items-center justify-end gap-2 px-4 py-2.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-right transition"
                  >
                    <div>
                      <span className="block text-[10px] uppercase tracking-wider text-slate-400">Next</span>
                      <span className="text-xs font-semibold text-slate-800">{nextArticle.title}</span>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-400" />
                  </button>
                )}
              </div>
            </>
          )}
        </article>

        {/* Desktop Table of Contents */}
        <aside className="hidden xl:block xl:col-span-2 bg-white border border-slate-200 rounded-2xl p-4 shadow-sm sticky top-20 space-y-2.5">
          <p className="text-[11px] font-bold uppercase tracking-wider text-slate-400">On this page</p>
          <ul className="space-y-1.5">
            {currentArticle?.sections.map((sec) => (
              <li key={sec.id}>
                <a
                  href={`#${sec.id}`}
                  className="block text-xs text-slate-600 hover:text-brand-600 transition leading-snug"
                >
                  {sec.heading}
                </a>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </div>
  );
};

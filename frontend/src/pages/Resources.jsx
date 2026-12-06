import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { growthApi } from '../api/growth';
import { BookOpen, Search, ArrowLeft } from 'lucide-react';

export const Resources = () => {
  const { slug } = useParams();
  const [articles, setArticles] = useState([]);
  const [article, setArticle] = useState(null);
  const [search, setSearch] = useState('');

  useEffect(() => {
    if (slug) {
      growthApi.getResource(slug).then((data) => {
        setArticle(data);
        document.title = data.seo_title || `${data.title} | Marginly Resources`;
      }).catch(() => {});
    } else {
      document.title = 'Academic Editorial Resource Center | Marginly';
      growthApi.listResources(search ? { search } : {}).then(setArticles).catch(() => {});
    }
  }, [slug, search]);

  if (slug && article) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-10 space-y-6">
        <Link to="/resources" className="inline-flex items-center space-x-1 text-xs font-semibold text-slate-500 hover:text-slate-800">
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Resources</span>
        </Link>
        <article className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm space-y-4">
          <span className="text-[11px] uppercase font-bold text-brand-700 bg-brand-50 px-2.5 py-1 rounded">{article.category}</span>
          <h1 className="text-2xl font-bold text-slate-900">{article.title}</h1>
          <p className="text-xs text-slate-400">By {article.author_name}</p>
          <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">{article.content_md}</p>
        </article>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-10 space-y-6">
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold text-slate-900">Academic Editorial Resource Center</h1>
        <p className="text-xs sm:text-sm text-slate-500">Guides on manuscript preparation, citation styles, and journal formatting.</p>
      </div>
      <div className="relative max-w-md mx-auto">
        <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
        <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search guides..." className="w-full text-xs bg-white border border-slate-300 rounded-lg pl-9 pr-4 py-2" />
      </div>
      <div className="grid md:grid-cols-2 gap-5">
        {articles.map((a) => (
          <Link key={a.id} to={`/resources/${a.slug}`} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:border-brand-400 transition space-y-2">
            <div className="flex items-center space-x-2 text-xs text-brand-700 font-bold">
              <BookOpen className="w-4 h-4" />
              <span>{a.category}</span>
            </div>
            <h2 className="text-base font-bold text-slate-900">{a.title}</h2>
            <p className="text-xs text-slate-600">{a.summary}</p>
          </Link>
        ))}
      </div>
    </div>
  );
};

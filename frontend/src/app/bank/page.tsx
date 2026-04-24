'use client';

import React, { useEffect, useState } from 'react';
import {
  Star,
  ChevronLeft,
  ChevronRight,
  TrendingUp,
  VerifiedUser,
  Print as PrintIcon,
} from '@mui/icons-material';
import Navbar from '@/components/layout/Navbar';
import { QuestionRecord, questionsApi } from '@/lib/api';
import { cn } from '@/lib/utils';

export default function QuestionBank() {
  const [questions, setQuestions] = useState<QuestionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    subject: '',
    difficulty: '',
    page: 1,
  });
  const [total, setTotal] = useState(0);

  const fetchBank = async () => {
    setLoading(true);
    try {
      const res = await questionsApi.getBank({
        subject: (!filters.subject || filters.subject === 'All Disciplines') ? undefined : filters.subject,
        difficulty: (!filters.difficulty || filters.difficulty === 'All Levels') ? undefined : filters.difficulty.toLowerCase(),
        page: filters.page,
        page_size: 10
      });

      setQuestions((res.data.questions || []) as QuestionRecord[]);
      setTotal(res.data.total || 0);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchBank();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  const renderStars = (level: string) => {
    const stars = level?.toLowerCase() === 'hard' ? 3 : level?.toLowerCase() === 'medium' ? 2 : 1;
    return (
      <div className="flex justify-center">
        {[...Array(3)].map((_, i) => (
          <Star
            key={i}
            className={cn('text-sm', i < stars ? 'text-amber-500' : 'text-outline-variant')}
            sx={{ fontSize: 16 }}
          />
        ))}
      </div>
    );
  };

  return (
    <div className="min-h-screen paper-texture">
      <Navbar />

      <main className="ml-64 p-8 lg:p-12 min-h-screen">
        <div className="max-w-[1200px] mx-auto">
          <div className="flex flex-col md:flex-row md:items-end justify-between mb-12 gap-6">
            <div>
              <h2 className="text-5xl text-primary font-jakarta font-bold">Institutional Bank</h2>
              <p className="text-lg text-on-surface-variant max-w-2xl mt-2">
                Your high-altitude archive of verified academic questions.
              </p>
            </div>
          </div>

          <section className="glass-card rounded-xl p-6 mb-6 grid grid-cols-1 md:grid-cols-4 gap-4 items-center">
            <div className="flex flex-col gap-1.5">
              <label className="text-[10px] font-bold text-on-surface-variant uppercase tracking-wider">Subject</label>
              <select
                value={filters.subject}
                onChange={(e) => setFilters({ ...filters, subject: e.target.value, page: 1 })}
                className="bg-surface-container rounded-lg border-none font-medium py-2 px-3 text-sm outline-none"
              >
                <option>All Disciplines</option>
                <option>Physics</option>
                <option>Chemistry</option>
                <option>Biology</option>
                <option>Mathematics</option>
                <option>History</option>
                <option>Geography</option>
                <option>Computer Science</option>
                <option>Economics</option>
                <option>General</option>
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <label className="text-[10px] font-bold text-on-surface-variant uppercase tracking-wider">Difficulty</label>
              <select
                value={filters.difficulty}
                onChange={(e) => setFilters({ ...filters, difficulty: e.target.value, page: 1 })}
                className="bg-surface-container rounded-lg border-none font-medium py-2 px-3 text-sm outline-none"
              >
                <option>All Levels</option>
                <option>Easy</option>
                <option>Medium</option>
                <option>Hard</option>
              </select>
            </div>
            <div className="col-span-2 text-right">
              <p className="text-xs font-bold text-primary opacity-60">Verified Units: {total}</p>
            </div>
          </section>

          <div className="glass-card rounded-xl overflow-hidden border border-emerald-900/5 mb-12">
            <table className="w-full border-collapse text-left">
              <thead>
                <tr className="bg-emerald-900/5 border-b border-emerald-900/10">
                  <th className="p-4 text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Question ID</th>
                  <th className="p-4 text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Question Content</th>
                  <th className="p-4 text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Subject</th>
                  <th className="p-4 text-[10px] font-bold text-on-surface-variant uppercase tracking-widest text-center">Level</th>
                  <th className="p-4 text-[10px] font-bold text-on-surface-variant uppercase tracking-widest text-right">Type</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-emerald-900/5">
                {loading ? (
                  <tr>
                    <td colSpan={5} className="p-20 text-center text-on-surface-variant italic">Accessing the archives...</td>
                  </tr>
                ) : questions.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="p-20 text-center text-on-surface-variant italic">No questions found in this wing of the library.</td>
                  </tr>
                ) : (
                  questions.map((q, idx) => (
                    <tr key={q._id || idx} className="hover:bg-white/40 transition-colors">
                      <td className="p-4 font-mono text-xs text-on-surface-variant">PG-QA-{String(idx + 1 + (filters.page - 1) * 10).padStart(4, '0')}</td>
                      <td className="p-4 max-w-md">
                        <p className="text-sm text-on-surface-variant line-clamp-2">{q.question_text}</p>
                      </td>
                      <td className="p-4">
                        <span className="px-3 py-1 bg-primary/10 text-primary text-[10px] font-bold rounded-full uppercase">
                          {q.subject}
                        </span>
                      </td>
                      <td className="p-4 text-center">
                        {renderStars(q.difficulty)}
                      </td>
                      <td className="p-4 text-right text-[10px] font-bold text-primary/40 uppercase">
                        {q.type}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>

            <div className="p-4 bg-white/40 flex items-center justify-between border-t border-emerald-900/10">
              <span className="text-[10px] font-bold text-on-surface-variant uppercase">Page {filters.page} of {Math.max(1, Math.ceil(total / 10))}</span>
              <div className="flex gap-2">
                <button
                  disabled={filters.page === 1}
                  onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
                  className="w-8 h-8 flex items-center justify-center rounded-lg border border-outline-variant hover:bg-white transition-colors disabled:opacity-20"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <button
                  disabled={filters.page * 10 >= total}
                  onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
                  className="w-8 h-8 flex items-center justify-center rounded-lg border border-outline-variant hover:bg-white transition-colors disabled:opacity-20"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="glass-card p-6 rounded-xl border-l-4 border-secondary-container">
              <div className="flex items-center gap-3 mb-2">
                <TrendingUp className="h-5 w-5 text-secondary-container" />
                <h4 className="text-xs font-bold text-primary uppercase">Institutional Trust</h4>
              </div>
              <p className="text-3xl font-bold text-primary">100%</p>
              <p className="text-[10px] font-bold text-on-surface-variant uppercase">Human-verified content</p>
            </div>
            <div className="glass-card p-6 rounded-xl border-l-4 border-primary">
              <div className="flex items-center gap-3 mb-2">
                <VerifiedUser className="h-5 w-5 text-primary" />
                <h4 className="text-xs font-bold text-primary uppercase">Model Accuracy</h4>
              </div>
              <p className="text-3xl font-bold text-primary">9.8/10</p>
              <p className="text-[10px] font-bold text-on-surface-variant uppercase">Subject distribution balanced</p>
            </div>
            <div className="glass-card p-6 rounded-xl bg-primary text-white overflow-hidden relative">
              <div className="relative z-10">
                <h4 className="text-xs font-bold mb-2 uppercase">Library Status</h4>
                <div className="flex items-center gap-2 mb-1">
                  <div className="w-2 h-2 bg-secondary-container rounded-full animate-pulse" />
                  <p className="text-sm font-bold">Archives Synchronized</p>
                </div>
              </div>
              <PrintIcon className="absolute -right-4 -bottom-4 text-emerald-900 text-[120px] opacity-20 transform rotate-12" />
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

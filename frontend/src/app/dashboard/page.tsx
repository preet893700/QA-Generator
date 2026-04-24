'use client';

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  TrendingUp,
  Users,
  BookOpen,
  Clock,
  ChevronRight,
  ArrowUpRight,
  BarChart3,
  Calendar,
  Loader2
} from 'lucide-react';
import Navbar from '@/components/layout/Navbar';
import { QuestionBankStats, QuestionRecord, questionsApi } from '@/lib/api';
import { cn } from '@/lib/utils';

export default function DashboardPage() {
  const [stats, setStats] = useState<QuestionBankStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [recentQuestions, setRecentQuestions] = useState<QuestionRecord[]>([]);

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      const [statsRes, questionsRes] = await Promise.all([
        questionsApi.getStats(),
        questionsApi.getBank({ page_size: 3 })
      ]);
      setStats(statsRes.data);
      setRecentQuestions((questionsRes.data.questions || []) as QuestionRecord[]);
    } catch (err) {
      console.error('Dashboard fetch error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    fetchDashboardData();
  }, []);

  const totalQuestions = stats?.total ?? 0;

  const statCards = [
    { label: 'Total Banked', value: totalQuestions || '0', icon: BookOpen, change: '+100%', color: 'text-primary' },
    { label: 'Subject Clusters', value: Object.keys(stats?.by_subject || {}).length || '0', icon: Users, change: 'Stable', color: 'text-secondary-container' },
    { label: 'Hard Level', value: stats?.by_difficulty?.hard || '0', icon: TrendingUp, change: 'Active', color: 'text-emerald-600' },
    { label: 'Generation Sync', value: '1.2s', icon: Clock, change: 'Optimal', color: 'text-blue-600' },
  ];

  return (
    <div className="min-h-screen crushed-paper">
      <Navbar />

      <main className="ml-64 p-8 max-w-7xl mx-auto space-y-8">
        <header className="flex justify-between items-end mb-8">
          <div>
            <motion.h1
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              className="text-5xl text-primary font-jakarta mb-2"
            >
              Academic Overview
            </motion.h1>
            <motion.p
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="text-lg text-on-surface-variant"
            >
              Real-time metrics from the Pinegrove Intelligence Engine.
            </motion.p>
          </div>
          <div className="flex gap-4">
            <button
              onClick={fetchDashboardData}
              className="px-6 py-3 bg-white border border-outline-variant rounded-xl font-bold flex items-center gap-2 hover:bg-surface-container transition-all"
            >
              {loading ? <Loader2 className="animate-spin h-4 w-4" /> : <Calendar className="h-4 w-4" />}
              Refresh Data
            </button>
          </div>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {statCards.map((stat, idx) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: idx * 0.1 }}
              className="glass-card p-6 rounded-3xl group hover:pine-pulse transition-all"
            >
              <div className="flex justify-between items-start mb-4">
                <div className={cn('p-3 rounded-2xl bg-surface-container-low', stat.color)}>
                  <stat.icon className="h-6 w-6" />
                </div>
                <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg">
                  {stat.change}
                </span>
              </div>
              <h3 className="text-on-surface-variant text-sm font-bold uppercase tracking-wider mb-1">{stat.label}</h3>
              <p className="text-3xl font-bold text-primary">{stat.value}</p>
            </motion.div>
          ))}
        </div>

        <div className="grid grid-cols-12 gap-8">
          <div className="col-span-12 lg:col-span-8 space-y-8">
            <div className="glass-card p-8 rounded-3xl min-h-[400px] flex flex-col">
              <div className="flex justify-between items-center mb-8">
                <h3 className="text-xl text-primary font-jakarta">Subject Distribution</h3>
                <div className="flex gap-2">
                  <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-primary/5 text-[10px] font-bold text-primary">
                    <div className="w-2 h-2 rounded-full bg-primary" />
                    Archive Capacity
                  </div>
                </div>
              </div>

              <div className="flex-1 flex items-end justify-around gap-4 pt-4">
                {stats?.by_subject ? Object.entries(stats.by_subject).map(([subj, count], idx) => (
                  <div key={subj} className="flex-1 flex flex-col items-center gap-2 group max-w-[60px]">
                    <motion.div
                      initial={{ height: 0 }}
                      animate={{ height: `${Math.min((count / Math.max(totalQuestions, 1)) * 100 + 10, 100)}%` }}
                      transition={{ delay: idx * 0.1, type: 'spring' }}
                      className="w-full rounded-t-lg bg-primary/20 group-hover:bg-primary/40 transition-colors relative"
                    >
                      <div className="absolute inset-x-0 bottom-0 bg-primary rounded-t-lg h-1/2 opacity-30" />
                      <div className="absolute -top-6 left-1/2 -translate-x-1/2 text-[10px] font-bold text-primary">{count}</div>
                    </motion.div>
                    <span className="text-[8px] font-bold text-on-surface-variant opacity-60 uppercase truncate w-full text-center">{subj}</span>
                  </div>
                )) : (
                  <div className="flex-1 flex items-center justify-center text-on-surface-variant italic">No data nodes mapped yet.</div>
                )}
              </div>
            </div>

            <div className="glass-card p-8 rounded-3xl">
              <div className="flex justify-between items-center mb-6">
                <h3 className="text-xl text-primary font-jakarta">Latest in Bank</h3>
                <button className="text-primary text-sm font-bold flex items-center gap-1 hover:underline">
                  View Full Library <ChevronRight className="h-4 w-4" />
                </button>
              </div>
              <div className="space-y-4">
                {recentQuestions.map((q, idx) => (
                  <div key={q._id || idx} className="flex items-center justify-between p-4 rounded-2xl hover:bg-surface-container-low transition-colors">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 rounded-xl bg-primary/5 flex items-center justify-center text-primary">
                        <BookOpen className="h-6 w-6" />
                      </div>
                      <div>
                        <h4 className="text-sm font-bold text-primary truncate max-w-md">{q.question_text}</h4>
                        <p className="text-[10px] text-on-surface-variant uppercase font-bold tracking-widest">{q.subject} • {q.difficulty}</p>
                      </div>
                    </div>
                    <span className="text-xs text-on-surface-variant opacity-60 font-medium">{q.type}</span>
                  </div>
                ))}
                {recentQuestions.length === 0 && (
                  <div className="p-8 text-center text-on-surface-variant italic">The bank is currently empty. Start by generating questions.</div>
                )}
              </div>
            </div>
          </div>

          <div className="col-span-12 lg:col-span-4 space-y-8">
            <div className="glass-card p-6 rounded-3xl bg-primary text-white">
              <div className="flex justify-between items-start mb-6">
                <div className="w-12 h-12 rounded-2xl bg-white/10 flex items-center justify-center">
                  <BarChart3 className="h-6 w-6 text-secondary-container" />
                </div>
                <button className="p-2 hover:bg-white/10 rounded-full transition-colors">
                  <ArrowUpRight className="h-5 w-5" />
                </button>
              </div>
              <h3 className="text-lg font-jakarta mb-2">Institutional Knowledge</h3>
              <p className="text-sm text-on-primary-container mb-6">
                Your archive has {totalQuestions} verified academic units.
              </p>
              <div className="w-full bg-white/10 h-3 rounded-full overflow-hidden">
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${Math.min((totalQuestions / 1000) * 100, 100)}%` }}
                  className="h-full bg-secondary-container shadow-[0_0_15px_rgba(251,191,3,0.5)]"
                />
              </div>
            </div>

            <div className="glass-card p-8 rounded-3xl">
              <h3 className="text-lg text-primary font-jakarta mb-6">Difficulty Split</h3>
              <div className="space-y-6">
                {['Easy', 'Medium', 'Hard'].map((lvl) => {
                  const count = stats?.by_difficulty?.[lvl.toLowerCase()] || 0;
                  const percent = totalQuestions ? (count / totalQuestions) * 100 : 0;
                  return (
                    <div key={lvl} className="space-y-2">
                      <div className="flex justify-between text-xs font-bold text-on-surface-variant uppercase">
                        <span>{lvl}</span>
                        <span>{count}</span>
                      </div>
                      <div className="w-full bg-surface-container h-1.5 rounded-full overflow-hidden">
                        <div className="bg-primary h-full" style={{ width: `${percent}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

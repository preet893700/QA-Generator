'use client';

import React, { useMemo, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AutoAwesome,
  EditNote,
  Check,
  Close,
  ExpandMore,
  Autorenew,
  WarningAmber,
  Analytics,
  FactCheck
} from '@mui/icons-material';

import Navbar from '@/components/layout/Navbar';
import {
  DiscardedQuestion,
  GenerationResult,
  generateApi,
  QuestionRecord,
  questionsApi,
  RetrievalMetadata,
} from '@/lib/api';
import { cn } from '@/lib/utils';

function stageLabel(stage: DiscardedQuestion['stage']) {
  if (stage === 'validation') return 'Validation';
  if (stage === 'deduplication') return 'Dedup';
  return 'Faithfulness';
}

function stageClasses(stage: DiscardedQuestion['stage']) {
  if (stage === 'validation') return 'bg-amber-100 text-amber-800';
  if (stage === 'deduplication') return 'bg-sky-100 text-sky-800';
  return 'bg-rose-100 text-rose-800';
}

export default function GeneratePage() {
  const [loading, setLoading] = useState(false);
  const [questions, setQuestions] = useState<QuestionRecord[]>([]);
  const [generationResult, setGenerationResult] = useState<GenerationResult | null>(null);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [formData, setFormData] = useState({
    subject: 'Mathematics',
    topic: '',
    difficulty: 'Medium',
    count: 5,
    type: 'MCQ'
  });

  const primaryRetrieval = useMemo<RetrievalMetadata | null>(() => {
    if (!generationResult) return null;
    const retrievalMetadata = generationResult.retrieval_metadata || {};
    return retrievalMetadata.MCQ
      ?? retrievalMetadata.descriptive
      ?? null;
  }, [generationResult]);

  const handleGenerate = async () => {
    if (!formData.topic) return alert('Please specify a topic focus.');
    setLoading(true);
    setQuestions([]);
    setGenerationResult(null);
    try {
      const res = await generateApi.generate({
        subject: formData.subject,
        topic: formData.topic,
        difficulty: formData.difficulty.toLowerCase(),
        num_questions: formData.count,
        question_type: formData.type
      });
      const normalizedResult: GenerationResult = {
        questions: res.data.questions || [],
        retrieval_metadata: res.data.retrieval_metadata || {},
        generation_id: res.data.generation_id || '',
        total_generated: res.data.total_generated ?? res.data.questions?.length ?? 0,
        raw_generated: res.data.raw_generated ?? res.data.total_generated ?? res.data.questions?.length ?? 0,
        validated_count: res.data.validated_count ?? res.data.total_generated ?? res.data.questions?.length ?? 0,
        total_saved: res.data.total_saved ?? res.data.questions?.length ?? 0,
        dedup_rejected: res.data.dedup_rejected ?? 0,
        faithfulness_rejected: res.data.faithfulness_rejected ?? 0,
        validation_rejected: res.data.validation_rejected ?? 0,
        warnings: res.data.warnings || [],
        discarded_questions: res.data.discarded_questions || [],
      };
      setGenerationResult(normalizedResult);
      setQuestions(normalizedResult.questions);
    } catch (err) {
      console.error(err);
      alert('Generation failed. Check console for details.');
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (questionId: string, action: 'approve' | 'reject') => {
    setProcessingId(questionId);
    try {
      if (action === 'approve') {
        await questionsApi.approve(questionId);
      } else {
        await questionsApi.reject(questionId);
      }
      setQuestions((prev) => prev.filter((q) => q._id !== questionId));
    } catch (err) {
      console.error(`Action ${action} failed:`, err);
    } finally {
      setProcessingId(null);
    }
  };

  const statCards = generationResult ? [
    { label: 'Requested', value: formData.count, tone: 'text-primary' },
    { label: 'Raw LLM', value: generationResult.raw_generated, tone: 'text-secondary-container' },
    { label: 'Validated', value: generationResult.validated_count, tone: 'text-emerald-700' },
    { label: 'Saved', value: generationResult.total_saved, tone: 'text-primary' },
    { label: 'Validation Rejected', value: generationResult.validation_rejected, tone: 'text-amber-700' },
    { label: 'Dedup Rejected', value: generationResult.dedup_rejected, tone: 'text-sky-700' },
    { label: 'Faithfulness Rejected', value: generationResult.faithfulness_rejected, tone: 'text-rose-700' },
  ] : [];

  return (
    <div className="min-h-screen paper-texture">
      <Navbar />

      <main className="ml-64 p-8 min-h-[calc(100vh-64px)] relative">
        <div className="fixed top-0 right-0 w-1/2 h-full -z-10 opacity-10 pointer-events-none">
          <img
            className="w-full h-full object-cover"
            src="https://lh3.googleusercontent.com/aida-public/AB6AXuC2Hwd376rKwC3Abrm8z8IG-VcEanCRnmOVyzREudkBq-TbSTnQ04C0I_4tMifqVFYVrlG5u_PT_yzpDADiYKM8vX8f_8Yf9DWjO-TDnedC2CBlgzL1ey2RMOL01eLOn5W4N4gk5Kjw9JSU9gYx-zb8MjPqN9r7DYqkwQOMtQHTAn15eUJnad6AHmAf81CGXPxp6QyJurSoG9aMd8BiMyqx7W6zX3CWpGshko_s7CzmKtc844EJR0sOCQszig7aTn9C0xC-pDsocEo"
            alt="Mountain Peak"
          />
        </div>

        <div className="max-w-7xl mx-auto space-y-8">
          <header>
            <h1 className="text-6xl text-primary font-jakarta font-bold mb-2 tracking-tight">Question Generator</h1>
            <p className="text-on-surface-variant text-lg">Craft sophisticated assessments with the precision of Pinegrove&apos;s heritage.</p>
          </header>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <section className="glass-card rounded-3xl p-8 space-y-8">
              <div className="space-y-6">
                <div className="space-y-2">
                  <label className="text-[10px] font-bold text-primary uppercase tracking-widest">Academic Subject</label>
                  <div className="relative">
                    <select
                      value={formData.subject}
                      onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
                      className="w-full sunken-input bg-surface-container-lowest border-none rounded-xl p-4 appearance-none focus:ring-2 focus:ring-primary text-on-surface font-medium outline-none"
                    >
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
                    <ExpandMore className="absolute right-4 top-4 pointer-events-none text-on-surface-variant" />
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-[10px] font-bold text-primary uppercase tracking-widest">Topic Focus</label>
                  <textarea
                    value={formData.topic}
                    onChange={(e) => setFormData({ ...formData, topic: e.target.value })}
                    className="w-full sunken-input bg-surface-container-lowest border-none rounded-xl p-4 focus:ring-2 focus:ring-primary resize-none outline-none text-sm leading-relaxed"
                    placeholder="Enter specific themes, chapters, or concepts to focus on..."
                    rows={3}
                  />
                </div>

                <div className="space-y-2">
                  <label className="text-[10px] font-bold text-primary uppercase tracking-widest">Difficulty Level</label>
                  <div className="grid grid-cols-3 gap-3 bg-surface-container-low p-2 rounded-2xl">
                    {['Easy', 'Medium', 'Hard'].map((lvl) => (
                      <button
                        key={lvl}
                        onClick={() => setFormData({ ...formData, difficulty: lvl })}
                        className={cn(
                          'py-3 px-4 rounded-xl transition-all font-bold text-sm',
                          formData.difficulty === lvl
                            ? 'bg-white text-primary shadow-sm border border-emerald-900/5 translate-y-[-2px]'
                            : 'text-on-surface-variant hover:bg-white/50'
                        )}
                      >
                        {lvl}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="flex justify-between items-center">
                    <label className="text-[10px] font-bold text-primary uppercase tracking-widest">Question Count</label>
                    <span className="text-2xl font-jakarta font-bold text-secondary-container">{formData.count}</span>
                  </div>
                  <div className="relative h-12 flex items-center px-2">
                    <div className="absolute w-[calc(100%-1rem)] h-1 bg-surface-container-highest rounded-full" />
                    <div className="absolute h-1 bg-secondary-container rounded-full" style={{ width: `${(formData.count / 20) * 100}%` }} />
                    <input
                      type="range"
                      min="1"
                      max="20"
                      value={formData.count}
                      onChange={(e) => setFormData({ ...formData, count: parseInt(e.target.value, 10) })}
                      className="absolute w-full opacity-0 cursor-pointer z-20"
                    />
                    <div className="absolute w-6 h-6 bg-secondary-container border-4 border-white rounded-full shadow-lg pointer-events-none transition-transform" style={{ left: `calc(${(formData.count / 20) * 100}% - 12px)` }} />
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-[10px] font-bold text-primary uppercase tracking-widest">Assessment Format</label>
                  <div className="flex flex-wrap gap-3">
                    {['MCQ', 'descriptive'].map((type) => (
                      <button
                        key={type}
                        onClick={() => setFormData({ ...formData, type })}
                        className={cn(
                          'px-6 py-2 rounded-full border-2 transition-all font-bold text-sm flex items-center gap-2',
                          formData.type === type ? 'border-primary bg-primary text-white' : 'border-outline-variant text-on-surface-variant hover:border-primary/30'
                        )}
                      >
                        {formData.type === type && <Check className="text-sm" />}
                        {type === 'MCQ' ? 'MCQ' : 'Descriptive'}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <button
                onClick={handleGenerate}
                disabled={loading}
                className="w-full py-5 bg-primary text-white rounded-2xl font-bold text-xl flex items-center justify-center gap-4 shadow-xl hover:translate-y-[-4px] transition-all active:scale-95 group disabled:opacity-50"
              >
                {loading ? <Autorenew className="animate-spin" /> : <AutoAwesome className="group-hover:rotate-12 transition-transform" />}
                {loading ? 'Consulting the Alchemist...' : 'Generate Paper'}
              </button>
            </section>

            <section className="glass-card rounded-3xl overflow-hidden flex flex-col relative min-h-[500px]">
              <div className="absolute inset-0 bg-gradient-to-tr from-emerald-900/5 to-amber-100/10 pointer-events-none" />
              <div className="p-8 border-b border-outline-variant/10 flex justify-between items-center relative z-10">
                <h3 className="text-xl text-primary font-jakarta font-bold flex items-center gap-2">
                  <EditNote className="text-secondary-container" />
                  Alchemist Preview
                </h3>
              </div>

              <div className="flex-1 p-8 relative overflow-y-auto">
                {loading ? (
                  <div className="space-y-4">
                    <div className="h-4 w-3/4 bg-amber-900/10 rounded animate-pulse" />
                    <div className="h-4 w-full bg-amber-900/10 rounded animate-pulse" />
                    <div className="h-4 w-5/6 bg-amber-900/10 rounded animate-pulse" />
                  </div>
                ) : generationResult ? (
                  <div className="space-y-6">
                    <div className="grid grid-cols-2 gap-3">
                      {statCards.map((stat) => (
                        <div key={stat.label} className="rounded-2xl bg-white/70 border border-emerald-900/10 p-4">
                          <div className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-2">{stat.label}</div>
                          <div className={cn('text-2xl font-jakarta font-bold', stat.tone)}>{stat.value}</div>
                        </div>
                      ))}
                    </div>

                    {generationResult.warnings && generationResult.warnings.length > 0 && (
                      <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4">
                        <div className="flex items-center gap-2 text-amber-800 font-bold mb-3">
                          <WarningAmber fontSize="small" />
                          Transparency Warnings
                        </div>
                        <div className="space-y-2">
                          {generationResult.warnings.map((warning, idx) => (
                            <p key={idx} className="text-sm text-amber-900/80">{warning}</p>
                          ))}
                        </div>
                      </div>
                    )}

                    {primaryRetrieval && (
                      <div className="rounded-2xl border border-emerald-900/10 bg-white/70 p-4">
                        <div className="flex items-center gap-2 text-primary font-bold mb-3">
                          <Analytics fontSize="small" />
                          Retrieval Context
                        </div>
                        <div className="space-y-2 text-sm text-on-surface-variant">
                          <p><span className="font-semibold text-primary">Query:</span> {primaryRetrieval.query_used}</p>
                          <p><span className="font-semibold text-primary">Sources:</span> {primaryRetrieval.source_documents || 'Unknown'}</p>
                          <p><span className="font-semibold text-primary">Chunks used:</span> {primaryRetrieval.num_chunks_retrieved}</p>
                        </div>
                        <div className="mt-4 space-y-3">
                          {(primaryRetrieval.chunks || []).map((chunk, idx) => (
                            <div key={`${chunk.source}-${chunk.chunk_index}-${idx}`} className="rounded-xl bg-surface-container-low p-3 text-sm">
                              <div className="font-semibold text-primary">{chunk.heading || 'Untitled section'}</div>
                              <div className="text-on-surface-variant">{chunk.source} • pp.{chunk.page_range || '-'}</div>
                              <div className="text-on-surface-variant">
                                rerank={chunk.rerank_score} • vector={chunk.vector_score}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    <div className="rounded-2xl border border-emerald-900/10 bg-white/70 p-4">
                      <div className="flex items-center gap-2 text-primary font-bold mb-3">
                        <FactCheck fontSize="small" />
                        Discarded Questions
                      </div>
                      {!generationResult.discarded_questions || generationResult.discarded_questions.length === 0 ? (
                        <p className="text-sm text-on-surface-variant">No questions were discarded in this run.</p>
                      ) : (
                        <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
                          {generationResult.discarded_questions.map((item, idx) => (
                            <div key={`${item.stage}-${idx}`} className="rounded-xl bg-surface-container-low p-3">
                              <div className="flex items-center gap-2 mb-2">
                                <span className={cn('px-2 py-1 rounded-full text-[10px] font-bold uppercase', stageClasses(item.stage))}>
                                  {stageLabel(item.stage)}
                                </span>
                              </div>
                              <div className="text-sm font-semibold text-primary">{item.question_text}</div>
                              <div className="text-sm text-on-surface-variant mt-1">{item.reason}</div>
                              {item.matched_existing && (
                                <div className="text-xs text-on-surface-variant mt-2">
                                  Closest existing match: {item.matched_existing}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="h-full flex flex-col items-center justify-center text-center">
                    <motion.div
                      initial={{ rotate: 1, scale: 0.95 }}
                      animate={{ rotate: -2 }}
                      className="w-full max-w-md aspect-[3/4] bg-[#fcf5e5] shadow-2xl rounded-sm relative p-10 overflow-hidden border border-amber-900/10"
                    >
                      <div className="h-full flex flex-col items-center justify-center text-center">
                        <p className="text-amber-900/30 text-sm font-jakarta italic">The parchment awaits your configuration.</p>
                      </div>

                      <motion.div
                        animate={{ rotate: -12 }}
                        className="absolute top-1/4 right-10 w-24 h-64 pointer-events-none"
                      >
                        <img
                          src="https://lh3.googleusercontent.com/aida-public/AB6AXuAgSEbAgbXHHrEQjgYL7g7ISXH0kb1cDuJunKOT4gq7Y17LOMVoYs32L6pt59jgUOw9tNJpaH8Kk07TScAhIZ1wzPI5wEQH-1xFYFLLyM7Dl6gAlfFjFPnG7lRGDf3bm6_PVJNEE-ViyF1uQ8hOLnYTOBEZmQbJ-QF4oqtmpKIl705QS8VFPk5mJmAtxTjJ4UQS-B5gSPndytt_AsWg8Ub7eRgHafr5EWN_n6qY31avqph_KGoF91PZRW595J3rI23ZTnin-g6vIA0"
                          className="w-full h-full object-contain drop-shadow-2xl"
                          alt="Quill"
                        />
                      </motion.div>
                    </motion.div>
                  </div>
                )}
              </div>
            </section>
          </div>

          <AnimatePresence>
            {questions.length > 0 && (
              <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="space-y-6 pt-12">
                <div className="flex justify-between items-end">
                  <div>
                    <h2 className="text-3xl text-primary font-jakarta font-bold">Review Pipeline</h2>
                    <p className="text-on-surface-variant text-sm">Approve questions to move them to the Institutional Bank.</p>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pb-24">
                  {questions.map((q, idx) => (
                    <motion.div
                      key={q._id || idx}
                      layout
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className="glass-card rounded-2xl p-6 border-l-4 border-secondary-container flex flex-col justify-between hover:shadow-xl transition-all group"
                    >
                      <div className="space-y-4">
                        <div className="flex justify-between items-start">
                          <span className="text-[10px] font-bold bg-primary text-white px-3 py-1 rounded-full uppercase">
                            {q.type} • {q.bloom_level || 'Synthesis'}
                          </span>
                        </div>
                        <h4 className="text-xl text-primary font-jakarta font-bold leading-tight">{q.question_text}</h4>
                        {q.options && (
                          <div className="grid grid-cols-2 gap-2">
                            {Object.entries(q.options).map(([key, val]) => (
                              <div key={key} className="p-2 bg-surface-container rounded-lg text-[11px] flex items-center gap-2">
                                <span className="w-5 h-5 flex items-center justify-center rounded-full bg-white font-bold">{key}</span>
                                <span className="text-on-surface-variant">{val}</span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>

                      <div className="mt-8 pt-6 border-t border-outline-variant/10 flex gap-4">
                        <button
                          onClick={() => handleAction(q._id, 'approve')}
                          disabled={processingId === q._id}
                          className="flex-1 py-3 bg-emerald-100 text-emerald-700 font-bold rounded-xl flex items-center justify-center gap-2 hover:bg-emerald-200 transition-all"
                        >
                          {processingId === q._id ? <Autorenew className="animate-spin h-4 w-4" /> : <Check fontSize="small" />} Approve
                        </button>

                        <button
                          onClick={() => handleAction(q._id, 'reject')}
                          disabled={processingId === q._id}
                          className="flex-1 py-3 bg-red-100 text-red-600 font-bold rounded-xl flex items-center justify-center gap-2 hover:bg-red-200 transition-all"
                        >
                          <Close fontSize="small" /> Reject
                        </button>
                      </div>
                    </motion.div>
                  ))}
                </div>
              </motion.section>
            )}
          </AnimatePresence>
        </div>
      </main>
    </div>
  );
}

'use client';

import React from 'react';
import { motion } from 'framer-motion';
import {
  ArrowForward,
  School,
  WorkspacePremium,
  Psychology,
  Verified,
  Translate,
  UploadFile,
  SettingsSuggest,
  Flag,
  Park,
  Star,
  CheckCircle,
  AutoAwesome,
} from '@mui/icons-material';
import { Bell, Search, UserCircle } from 'lucide-react';
import Link from 'next/link';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-background antialiased overflow-x-hidden font-inter">
      <nav className="sticky top-0 w-full z-50 flex justify-between items-center px-6 py-3 bg-white/60 backdrop-blur-xl font-jakarta antialiased shadow-sm border-b border-emerald-900/10">
        <div className="text-xl font-bold tracking-tight text-emerald-900">
          Pinegrove QA
        </div>
        <div className="hidden md:flex items-center gap-8">
          <Link href="/dashboard" className="text-emerald-900 border-b-2 border-amber-400 pb-1 hover:text-emerald-700 transition-colors font-medium">Dashboard</Link>
          <Link href="/bank" className="text-emerald-900/60 hover:text-emerald-700 transition-colors font-medium">Question Bank</Link>
          <a href="#" className="text-emerald-900/60 hover:text-emerald-700 transition-colors font-medium">Support</a>
        </div>
        <div className="flex items-center gap-4">
          <div className="relative hidden sm:block">
            <input
              className="bg-surface-container-low border-none rounded-full px-4 py-1.5 text-sm focus:ring-2 focus:ring-primary w-48 outline-none"
              placeholder="Search resources..."
              type="text"
            />
            <Search className="absolute right-3 top-2 h-4 w-4 text-emerald-900/50" />
          </div>
          <button className="text-emerald-900 scale-95 duration-200 hover:text-primary transition-colors">
            <Bell className="h-5 w-5" />
          </button>
          <button className="text-emerald-900 scale-95 duration-200 hover:text-primary transition-colors">
            <UserCircle className="h-5 w-5" />
          </button>
        </div>
      </nav>

      <header className="relative h-[921px] flex items-center justify-center overflow-hidden hero-gradient">
        <div className="absolute inset-0 z-0">
          <div
            className="absolute bottom-0 w-full h-2/3 bg-cover bg-no-repeat opacity-40 mix-blend-multiply mountain-mask"
            style={{
              backgroundImage: "url('https://lh3.googleusercontent.com/aida-public/AB6AXuBAFAP7eLs7ofqK4tbU0qXXmuRaRzWz1daYlNPUvPQ6PRkBpoRpUFZi_X19vJIny8NFg58d_Ri-wbqR9gSvrspAk3pwarkteaGHULtw5u4n8WN6RwFhKB6RVdOIVR-6FJ07rFqhve7MqJCHR59M335YmfWaHjDQtmHL8up3oVkpWpt7oym6zbwB4NlxzpSKJ2FfuLORjaZ_XLnbrpk8qeUnt63T1R5eEuTLgLRsDPzEQKHLZSarF-Oeojd1AYuAvDUkJKsKYwinviU')",
            }}
          />

          <div className="absolute bottom-10 left-10 text-primary opacity-20">
            <Park sx={{ fontSize: 120 }} />
          </div>
          <div className="absolute top-20 right-20 text-secondary-container opacity-30 animate-pulse">
            <Star sx={{ fontSize: 180 }} />
          </div>
        </div>

        <div className="relative z-10 text-center px-6 max-w-4xl mx-auto flex flex-col items-center">
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="mb-8 p-4 bg-secondary-container rounded-full shadow-lg border-4 border-white/20 transform hover:rotate-12 transition-transform cursor-pointer"
          >
            <WorkspacePremium className="text-5xl text-on-secondary-container" />
            <p className="text-[10px] font-bold uppercase tracking-widest mt-1 text-on-secondary-container">Pinegrove A+</p>
          </motion.div>

          <motion.h1
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.2 }}
            className="text-6xl text-primary font-jakarta font-bold mb-6 leading-tight"
          >
            Empowering Himachal&apos;s Educators with AI.
          </motion.h1>

          <motion.p
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.3 }}
            className="text-lg text-on-surface-variant max-w-2xl mb-10 leading-relaxed"
          >
            Generate high-quality, curriculum-aligned questions in seconds using Pinegrove&apos;s Intelligence Engine. Built for the academic altitude of elite learning institutions.
          </motion.p>

          <motion.div
            initial={{ y: 20, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ delay: 0.4 }}
            className="flex flex-col sm:flex-row gap-4"
          >
            <Link href="/dashboard" className="glass-card px-10 py-4 rounded-xl font-bold text-primary flex items-center gap-3 group transition-all hover:translate-y-[-4px]">
              Enter Dashboard
              <ArrowForward className="group-hover:translate-x-1 transition-transform" />
            </Link>
            <button className="bg-primary text-white px-10 py-4 rounded-xl font-bold flex items-center gap-3 transition-all hover:bg-primary/90 shadow-xl">
              View Methodology
              <School />
            </button>
          </motion.div>
        </div>

        <div className="absolute bottom-20 right-10 md:right-40 animate-bounce transition-all duration-[3000ms]">
          <div className="glass-card p-6 rounded-2xl flex flex-col items-center border-secondary-container/30 border-2">
            <AutoAwesome className="text-secondary-container text-4xl mb-2" />
            <span className="text-xs font-bold text-primary tracking-widest uppercase">AI ENGINE ACTIVE</span>
          </div>
        </div>
      </header>

      <section className="py-24 px-8 max-w-7xl mx-auto">
        <div className="text-center mb-16">
          <h2 className="text-4xl text-primary font-jakarta font-bold">Academic Rigor Meets Neural Intelligence</h2>
          <p className="text-on-surface-variant mt-4 font-medium">State-of-the-art tools tailored for the Pinegrove curriculum</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
          <motion.div whileHover={{ y: -4 }} className="md:col-span-8 glass-card p-8 rounded-3xl overflow-hidden relative group transition-all">
            <div className="relative z-10">
              <Psychology className="text-primary text-5xl mb-4" />
              <h3 className="text-2xl text-primary font-jakarta font-bold mb-2">Cognitive Question Synthesis</h3>
              <p className="text-on-surface-variant max-w-md">Our engine analyzes learning outcomes to generate multi-modal questions ranging from recall to complex evaluation.</p>
            </div>
            <div className="absolute right-[-40px] bottom-[-40px] opacity-10 group-hover:opacity-20 transition-opacity">
              <Psychology sx={{ fontSize: 280 }} />
            </div>
          </motion.div>

          <motion.div whileHover={{ y: -4 }} className="md:col-span-4 bg-primary text-white p-8 rounded-3xl flex flex-col justify-between transition-all">
            <div>
              <Verified className="text-secondary-container text-5xl mb-4" />
              <h3 className="text-2xl font-jakarta font-bold mb-2">Curriculum Guardrails</h3>
            </div>
            <p className="text-on-primary-container opacity-80">Every question is cross-referenced with institutional standards automatically.</p>
          </motion.div>

          <motion.div whileHover={{ y: -4 }} className="md:col-span-4 glass-card p-8 rounded-3xl flex flex-col items-center text-center transition-all">
            <div className="w-16 h-16 bg-white rounded-full flex items-center justify-center shadow-md mb-4">
              <Translate className="text-secondary-container" />
            </div>
            <h3 className="text-xs font-bold text-primary uppercase tracking-widest mb-2">Multilingual Mastery</h3>
            <p className="text-on-surface-variant text-sm">Support for Hindi, English, and regional dialects with native fluency.</p>
          </motion.div>

          <motion.div whileHover={{ y: -4 }} className="md:col-span-8 glass-card p-8 rounded-3xl flex items-center gap-8 group transition-all">
            <div className="w-48 h-32 relative overflow-hidden rounded-xl shadow-lg">
              <img
                src="https://lh3.googleusercontent.com/aida-public/AB6AXuAVrJlGcG10yMUz3iDbl7fpOTr-ltQNVI1axxcrDU2EOUTI_U95xQC44xxqRH9ZV-L8cCY4nXYsVeGYUV8vLTiyf5TiLTxNEQYkUGyzDOav7bGEl_UvywDID6dJ2H3BUsFCBoHdE9v-3fFwlZMc7Pu05HR7dQcddHBiCCKU9yjJDYwEAEfPxfglXSXVEZ8vEw48dIknm_AYAjNdTAmE596A_acqrLctBVhiJkqy0-11gsV5FXcUsPcaMIO_JTiq4DrMmcoscTtwhc8"
                alt="Textbook Analysis"
                className="w-full h-full object-cover group-hover:scale-105 transition-transform"
              />
            </div>
            <div>
              <h3 className="text-2xl text-primary font-jakarta font-bold">Rapid Document Ingestion</h3>
              <p className="text-on-surface-variant">Upload PDFs, scans, or handwritten notes to build your question bank instantly.</p>
            </div>
          </motion.div>
        </div>
      </section>

      <section className="bg-surface-container py-24">
        <div className="max-w-7xl mx-auto px-8">
          <div className="flex flex-col md:flex-row items-center gap-16">
            <div className="md:w-1/2">
              <h2 className="text-5xl text-primary font-jakarta font-bold mb-6">Ascending the Peak: The Journey</h2>
              <p className="text-lg text-on-surface-variant mb-12">Our generation process mimics the ascent of a mountain, disciplined, structured, and rewarding at the summit.</p>
              <div className="space-y-12">
                <div className="flex gap-6 items-start relative">
                  <div className="absolute left-6 top-12 bottom-[-48px] w-0.5 bg-primary/10" />
                  <div className="bg-primary text-white w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0 z-10 shadow-lg">
                    <UploadFile />
                  </div>
                  <div>
                    <h4 className="text-2xl text-primary font-jakarta font-bold">Base Camp: Ingest</h4>
                    <p className="text-on-surface-variant">Upload your reference material, from 10th-grade biology to high-level philosophy.</p>
                  </div>
                </div>
                <div className="flex gap-6 items-start relative">
                  <div className="absolute left-6 top-12 bottom-[-48px] w-0.5 bg-primary/10" />
                  <div className="bg-secondary-container text-white w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0 z-10 shadow-lg">
                    <SettingsSuggest />
                  </div>
                  <div>
                    <h4 className="text-2xl text-primary font-jakarta font-bold">The Ascent: Calibrate</h4>
                    <p className="text-on-surface-variant">Set difficulty levels, question types (MCQ, Long Answer), and Bloom&apos;s Taxonomy goals.</p>
                  </div>
                </div>
                <div className="flex gap-6 items-start">
                  <div className="bg-primary text-white w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0 z-10 shadow-lg">
                    <Flag />
                  </div>
                  <div>
                    <h4 className="text-2xl text-primary font-jakarta font-bold">The Summit: Generate</h4>
                    <p className="text-on-surface-variant">Receive a curated set of high-altitude academic content ready for distribution.</p>
                  </div>
                </div>
              </div>
            </div>
            <div className="md:w-1/2 relative">
              <div className="glass-card p-4 rounded-3xl rotate-2 shadow-2xl relative z-10">
                <img
                  src="https://lh3.googleusercontent.com/aida-public/AB6AXuA5bnns_V0IfAZYlsixTufO7ibT2mRlYq4frOXEIFG4gCu160UVKThQ0kPP_xhkmjCUY_ngB1i3tBMs_crgwmMmM1Zx_b_VLcmPWK4IE4ZMnjT4IhOcGlxoaeWpXZBiS9iLYRVT98oXeqMPlVXmnURnBX5_K49hiH3qFeo4Y0hIqxXoJ5ykTjp64s_oT3jsvkpLkYIGIKn_TnFitDnbP8ik2z7kskpM4v7OwW7ddexo447SdjaiWJh4_8WdlCxUm-8qmm0f5spIJtI"
                  alt="Student learning"
                  className="rounded-2xl w-full h-[500px] object-cover"
                />
                <div className="absolute -bottom-6 -left-6 bg-white p-6 rounded-2xl shadow-xl max-w-xs -rotate-3 border border-emerald-900/10">
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle className="text-emerald-600" />
                    <span className="font-bold text-primary">Quality Verified</span>
                  </div>
                  <p className="text-xs text-on-surface-variant">&ldquo;The Pinegrove Intelligence Engine has reduced our exam preparation time by 85% while increasing question diversity.&rdquo;</p>
                  <p className="text-[10px] font-bold mt-2 uppercase text-secondary-container">Dean of Academics</p>
                </div>
              </div>
              <div className="absolute -top-10 -right-10 w-40 h-40 bg-secondary-container/20 rounded-full blur-3xl" />
            </div>
          </div>
        </div>
      </section>

      <footer className="w-full py-12 px-12 bg-primary text-white border-t border-white/10 mt-auto">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center gap-8">
          <div className="opacity-80 text-xs font-bold uppercase tracking-widest">
            © 2024 Pinegrove Academic Systems. Established in the Himalayas.
          </div>
          <div className="flex gap-8 text-xs font-bold uppercase tracking-widest">
            <a href="#" className="hover:text-secondary-container transition-colors">Privacy Policy</a>
            <a href="#" className="hover:text-secondary-container transition-colors">Institutional Terms</a>
            <a href="#" className="hover:text-secondary-container transition-colors">Contact Warden</a>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-secondary-container animate-pulse" />
            <span className="text-xs font-bold uppercase tracking-widest text-secondary-container">System Status: Optimal</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

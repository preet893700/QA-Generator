'use client';

import React from 'react';
import { motion } from 'framer-motion';
import {
  User,
  Shield,
  Bell,
  Globe,
  CreditCard,
  Database,
  ChevronRight,
  LogOut
} from 'lucide-react';
import Navbar from '@/components/layout/Navbar';
import { cn } from '@/lib/utils';

export default function SettingsPage() {
  const sections = [
    {
      title: 'Institutional Profile',
      icon: User,
      items: [
        { label: 'School Name', value: 'Pinegrove Academy', type: 'text' },
        { label: 'Administrator Email', value: 'admin@pinegrove.in', type: 'email' },
        { label: 'Campus Location', value: 'Subathu, Himachal Pradesh', type: 'text' },
      ]
    },
    {
      title: 'Security & Access',
      icon: Shield,
      items: [
        { label: 'Two-Factor Authentication', value: 'Enabled', type: 'toggle' },
        { label: 'API Keys', value: 'Manage Keys', type: 'link' },
        { label: 'Login History', value: 'View Logs', type: 'link' },
      ]
    },
    {
      title: 'Generation Engine',
      icon: Database,
      items: [
        { label: 'Default Model', value: 'Himalayan-GPT-4', type: 'select' },
        { label: 'Knowledge Base', value: 'Pinegrove Private Archive', type: 'text' },
        { label: 'Max Token Limit', value: '2048', type: 'number' },
      ]
    }
  ];

  return (
    <div className="min-h-screen crushed-paper">
      <Navbar />

      <main className="ml-64 p-8 max-w-5xl mx-auto space-y-8">
        <header className="mb-12">
          <motion.h1
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-5xl text-primary font-jakarta mb-2"
          >
            Settings
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-lg text-on-surface-variant"
          >
            Manage your institution&apos;s digital footprint and AI configuration.
          </motion.p>
        </header>

        <div className="grid grid-cols-12 gap-8">
          <div className="col-span-12 lg:col-span-3 space-y-2">
            {[
              { label: 'Profile', icon: User, active: true },
              { label: 'Security', icon: Shield },
              { label: 'Notifications', icon: Bell },
              { label: 'Language', icon: Globe },
              { label: 'Billing', icon: CreditCard },
            ].map((nav) => (
              <button
                key={nav.label}
                className={cn(
                  'w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all font-bold text-sm',
                  nav.active
                    ? 'bg-primary text-white shadow-lg'
                    : 'text-on-surface-variant hover:bg-surface-container'
                )}
              >
                <nav.icon className="h-4 w-4" />
                {nav.label}
              </button>
            ))}

            <div className="pt-8">
              <button className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-red-600 font-bold text-sm hover:bg-red-50 transition-all">
                <LogOut className="h-4 w-4" />
                Sign Out
              </button>
            </div>
          </div>

          <div className="col-span-12 lg:col-span-9 space-y-8">
            {sections.map((section, sIdx) => (
              <motion.section
                key={section.title}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: sIdx * 0.1 }}
                className="glass-card p-8 rounded-3xl"
              >
                <div className="flex items-center gap-3 mb-8 pb-4 border-b border-outline-variant">
                  <div className="p-2 rounded-lg bg-primary/5 text-primary">
                    <section.icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-xl text-primary font-jakarta">{section.title}</h3>
                </div>

                <div className="space-y-6">
                  {section.items.map((item) => (
                    <div key={item.label} className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                      <label className="text-sm font-bold text-on-surface-variant uppercase tracking-wider">{item.label}</label>

                      <div className="flex items-center gap-4">
                        {item.type === 'text' || item.type === 'email' || item.type === 'number' ? (
                          <input
                            type={item.type}
                            defaultValue={item.value}
                            className="bg-surface-container-low border-none rounded-xl px-4 py-2 text-sm text-primary font-medium w-64 sunken-input focus:ring-2 focus:ring-primary outline-none"
                          />
                        ) : item.type === 'toggle' ? (
                          <div className="w-10 h-5 bg-emerald-600 rounded-full relative p-1 cursor-pointer">
                            <div className="w-3 h-3 bg-white rounded-full absolute right-1" />
                          </div>
                        ) : (
                          <button className="text-primary font-bold text-sm flex items-center gap-1 hover:underline">
                            {item.value} <ChevronRight className="h-4 w-4" />
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </motion.section>
            ))}

            <div className="flex justify-end gap-4 pt-4">
              <button className="px-8 py-4 text-on-surface-variant font-bold hover:bg-surface-container rounded-2xl transition-all">
                Discard Changes
              </button>
              <button className="px-8 py-4 bg-primary text-white font-bold rounded-2xl shadow-xl hover:bg-primary/90 transition-all active:scale-95">
                Save institutional Policy
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

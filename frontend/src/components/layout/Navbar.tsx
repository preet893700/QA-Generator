'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Bell, UserCircle, Search } from 'lucide-react';

export default function Navbar() {
  const pathname = usePathname();

  // Don't show top navbar on landing page (it has its own)
  if (pathname === '/') return null;

  return (
    <header className="sticky top-0 w-[calc(100%-16rem)] ml-64 z-50 flex justify-between items-center px-6 py-3 bg-white/60 backdrop-blur-xl border-b border-primary/10 shadow-sm font-jakarta antialiased">

      <div className="flex items-center gap-8">
        <span className="text-xl font-bold tracking-tight text-primary">Pinegrove QA</span>
        <nav className="hidden md:flex items-center gap-6">
          <Link href="/dashboard" className="text-on-surface-variant hover:text-primary transition-colors font-medium">Dashboard</Link>
          <Link href="/bank" className="text-primary border-b-2 border-secondary-container pb-1 font-medium">Question Bank</Link>
          <Link href="/support" className="text-on-surface-variant hover:text-primary transition-colors font-medium">Support</Link>
        </nav>
      </div>

      <div className="flex items-center gap-4">
        <div className="relative hidden lg:block">
          <input 
            className="pl-10 pr-4 py-2 bg-surface-container-low border-none rounded-full text-sm focus:ring-2 focus:ring-primary-container w-64 outline-none" 
            placeholder="Search resources..." 
            type="text"
          />
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-on-surface-variant" />
        </div>
        <div className="flex gap-2">
          <button className="p-2 text-on-surface-variant hover:text-primary hover:bg-surface-container rounded-full transition-all">
            <Bell className="h-5 w-5" />
          </button>
          <button className="p-2 text-on-surface-variant hover:text-primary hover:bg-surface-container rounded-full transition-all">
            <UserCircle className="h-5 w-5" />
          </button>
        </div>
      </div>
    </header>
  );
}

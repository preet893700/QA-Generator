'use client';

import React from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import Dashboard from '@mui/icons-material/Dashboard';

import UploadFile from '@mui/icons-material/UploadFile';
import AutoAwesome from '@mui/icons-material/AutoAwesome';
import Storage from '@mui/icons-material/Storage';

import Settings from '@mui/icons-material/Settings';
import { 
  PlusCircle as PlusIcon,
  Mountain as LogoIcon
} from 'lucide-react';

import { cn } from '@/lib/utils';

export default function Sidebar() {
  const pathname = usePathname();

  const navLinks = [
    { name: 'Dashboard', href: '/dashboard', icon: Dashboard },

    { name: 'Ingest', href: '/ingest', icon: UploadFile },
    { name: 'Generate', href: '/generate', icon: AutoAwesome },
    { name: 'Question Bank', href: '/bank', icon: Storage },

    { name: 'Settings', href: '/settings', icon: Settings },
  ];


  // Navigation is visible on ALL pages as per mandate


  return (
    <aside className="fixed left-0 top-0 h-screen w-64 flex flex-col pt-8 bg-primary dark:bg-slate-950 border-r border-emerald-800 shadow-2xl z-[60]">
      <div className="px-6 mb-10 flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-secondary-container flex items-center justify-center shadow-lg">
          <LogoIcon className="h-6 w-6 text-primary fill-current" />
        </div>
        <div>
          <h1 className="text-white font-bold font-jakarta text-lg tracking-tight leading-none">Pinegrove</h1>
          <p className="text-on-primary-container opacity-60 text-[10px] uppercase tracking-widest">Academic Altitude</p>
        </div>
      </div>

      <nav className="flex-1 flex flex-col gap-1 px-2">
        {navLinks.map((link) => {
          const isActive = pathname === link.href;
          return (
            <Link
              key={link.href}
              href={link.href}
              className={cn(
                "flex items-center gap-3 px-4 py-3 rounded-lg transition-all duration-300 font-jakarta text-sm font-medium",
                isActive 
                  ? "bg-primary-container text-secondary-container shadow-[0_0_15px_rgba(251,191,36,0.2)]" 
                  : "text-on-primary-container opacity-70 hover:bg-primary-container/50 hover:translate-x-1"
              )}
            >
              <link.icon className={cn("h-5 w-5", isActive ? "fill-current" : "")} />
              {link.name}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 mt-auto">
        <Link href="/generate" className="w-full py-3 bg-secondary-container text-on-secondary-container font-bold rounded-xl flex items-center justify-center gap-2 hover:bg-secondary-container/90 transition-colors shadow-lg">
          <PlusIcon className="h-5 w-5" />
          New Generation
        </Link>
      </div>
    </aside>
  );
}

'use client';

import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { 
  CloudUpload, 
  AutoStories, 
  Tune, 
  Forest, 
  Shield, 
  AutoAwesome,
  CheckCircle,
  ErrorOutlined,
  Autorenew
} from '@mui/icons-material';


import Navbar from '@/components/layout/Navbar';
import { ingestApi } from '@/lib/api';
import { cn } from '@/lib/utils';

export default function IngestPage() {
  const [files, setFiles] = useState<{name: string, status: string, progress: number, step: string}[]>([]);
  const [activeTask, setActiveTask] = useState<{id: string, name: string} | null>(null);
  const [subject, setSubject] = useState('Physics');
  
  const pollingRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    return () => {
      if (pollingRef.current) clearInterval(pollingRef.current);
    };
  }, []);

  const startPolling = (taskId: string, fileName: string) => {
    if (pollingRef.current) clearInterval(pollingRef.current);
    
    pollingRef.current = setInterval(async () => {
      try {
        const res = await ingestApi.getStatus(taskId);
        const { status, step, progress, error_message } = res.data;

        setFiles(prev => prev.map(f => 
          f.name === fileName ? { ...f, status, progress, step: error_message || step } : f
        ));

        if (status === 'completed' || status === 'failed') {
          if (pollingRef.current) clearInterval(pollingRef.current);
          setActiveTask(null);
        }
      } catch (err) {
        console.error("Polling error:", err);
        if (pollingRef.current) clearInterval(pollingRef.current);
      }
    }, 2000);
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files) return;
    const newFiles = Array.from(e.target.files);
    
    for (const file of newFiles) {
      // Add to UI list
      setFiles(prev => [...prev, { name: file.name, status: 'uploading', progress: 0, step: 'Starting upload...' }]);
      
      try {
        const res = await ingestApi.upload(file);
        const taskId = res.data.task_id;
        setActiveTask({ id: taskId, name: file.name });
        startPolling(taskId, file.name);
      } catch (err) {
        console.error(err);
        setFiles(prev => prev.map(f => f.name === file.name ? { ...f, status: 'failed', step: 'Upload failed' } : f));
      }
    }
  };

  const currentFile = files.length > 0 ? files[files.length - 1] : null;

  return (
    <div className="min-h-screen crushed-paper">
      <Navbar />
      
      <main className="ml-64 p-8 flex-1 max-w-[1200px] mx-auto w-full">
        <div className="mb-12">
          <motion.h2 
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-6xl text-primary font-jakarta font-bold mb-2 tracking-tight"
          >
            Ingest Materials
          </motion.h2>
          <motion.p 
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="text-lg text-on-surface-variant max-w-2xl"
          >
            Elevate your academic content. Upload textbooks or research papers to trigger the Himalayan AI ingestion pipeline.
          </motion.p>
        </div>

        <div className="grid grid-cols-12 gap-8">
          {/* Main Upload Zone */}
          <div className="col-span-12 lg:col-span-8 space-y-8">
            <motion.div 
              initial={{ opacity: 0, scale: 0.98 }}
              animate={{ opacity: 1, scale: 1 }}
              className="glass-card rounded-3xl p-12 flex flex-col items-center justify-center border-2 border-dashed border-primary/20 transition-all cursor-pointer group relative overflow-hidden min-h-[450px]"
            >
              <div className="absolute inset-0 opacity-10 pointer-events-none">
                <img 
                  className="w-full h-full object-cover" 
                  src="https://lh3.googleusercontent.com/aida-public/AB6AXuD9oaHOANQjvssiWSbki_fTQarIXv1qIX7AUYNA-lie_VkuaBpqzY-kUWoUxibs6N_daw5dzR5Y6m1UP5mgCPQNlXh_PsA7_ZkRUXIZdhdJCGhawzQFxAilTMLC9cD1NbXgPeKUGEmcurfqozSBWwRgmlPlfceZvomZAA65ahI7k9n9cF1N8_dV7lgOgYU8HrvBJf9_22oaLZG2jHzDr3lh9noiC9J6zOIYSJ5LIg07UHc0_NNlP0GvbtkhaorhlMC9Tcmf1et4OCY" 
                  alt="Himalayan Peaks" 
                />
              </div>
              
              <div className="relative z-10 flex flex-col items-center text-center">
                <div className={cn(
                  "w-24 h-24 mb-8 rounded-full flex items-center justify-center transition-all duration-500 shadow-2xl",
                  activeTask ? "bg-secondary-container animate-pulse" : "bg-primary text-white group-hover:scale-110"
                )}>
                  {activeTask ? <Autorenew className="animate-spin text-primary" sx={{ fontSize: 48 }} /> : <CloudUpload sx={{ fontSize: 48 }} />}
                </div>

                <h3 className="text-3xl text-primary font-jakarta font-bold mb-3">
                  {activeTask ? "Ascending the Peaks..." : "Drop Academic Materials"}
                </h3>
                <p className="text-on-surface-variant font-medium mb-10">
                  {activeTask ? `Processing ${activeTask.name}` : "Support for PDF (Max 50MB)"}
                </p>
                
                {!activeTask && (
                  <div className="flex gap-4">
                    <label className="px-10 py-4 bg-primary text-white font-bold rounded-2xl shadow-lg hover:translate-y-[-2px] transition-all cursor-pointer active:scale-95">
                      Browse Files
                      <input type="file" className="hidden" accept=".pdf" onChange={handleUpload} />
                    </label>
                  </div>
                )}
              </div>
            </motion.div>

            {/* Real-time Status List */}
            <div className="space-y-4">
              {files.map((file, idx) => (
                <div key={idx} className="glass-card rounded-2xl p-6 flex items-center gap-6">
                  <div className={cn(
                    "w-16 h-16 rounded-2xl flex items-center justify-center",
                    file.status === 'completed' ? "bg-emerald-100 text-emerald-700" : 
                    file.status === 'failed' ? "bg-red-100 text-red-700" : "bg-primary/10 text-primary"
                  )}>
                    {file.status === 'completed' ? <CheckCircle /> : 
                     file.status === 'failed' ? <ErrorOutlined /> : <AutoStories />}
                  </div>


                  <div className="flex-1">
                    <div className="flex justify-between items-end mb-2">
                      <h4 className="text-sm font-bold text-primary truncate">{file.name}</h4>
                      <span className="text-[10px] font-bold text-on-surface-variant uppercase">{file.progress}%</span>
                    </div>
                    <div className="w-full bg-surface-container-highest h-2 rounded-full overflow-hidden">
                      <motion.div 
                        initial={{ width: 0 }}
                        animate={{ width: `${file.progress}%` }}
                        className={cn(
                          "h-full rounded-full transition-all duration-500",
                          file.status === 'completed' ? "bg-emerald-500" : 
                          file.status === 'failed' ? "bg-red-500" : "bg-secondary-container"
                        )}
                      />
                    </div>
                    <span className="text-[10px] font-bold text-on-surface-variant mt-1 block uppercase tracking-tighter">
                      {file.step}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Settings & Animation Sidebar */}
          <div className="col-span-12 lg:col-span-4 space-y-8">
            <div className="glass-card rounded-3xl p-8 space-y-8">
              <h3 className="text-2xl text-primary font-jakarta font-bold flex items-center gap-3 border-b border-outline-variant pb-4">
                <Tune className="text-secondary-container" />
                Parameters
              </h3>
              
              <div className="space-y-4">
                <label className="text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Academic Subject</label>
                <select 
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="w-full bg-white border-none rounded-2xl py-4 px-4 sunken-input focus:ring-2 focus:ring-primary text-primary font-bold outline-none"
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
              </div>

              {/* 3D Animation (Real-time synced) */}
              <div className="relative w-full aspect-square bg-emerald-950 rounded-3xl overflow-hidden group shadow-2xl">
                <div className="absolute inset-0 bg-gradient-to-br from-emerald-900 to-black opacity-80" />
                <img 
                  className="w-full h-full object-cover mix-blend-overlay opacity-40" 
                  src="https://lh3.googleusercontent.com/aida-public/AB6AXuDkmA9BZi_bHViJ37YPjkchxCzZVPfKT_HVErBShih4tohNJn4u40c4E-vjYv5RWi_Y0MWkcUg_P4K432p_aNTqoeV6QPWs_BfHzlnqzooxalAAu8G9_CexpMUS46kOFEvufimkOse7syw1EwhtFVd8kP6VPPCwGJFnlu0ztsC3Oq-YN4K6hxCO14gv_aVObXYdMsnMhoCFtcgYbQ1mZuEtoskfw6rNXuX-Y65lu3TGKf62qWhd7gDSrgPAPXxNI1RBGpKoMImuATs" 
                  alt="Neural Links" 
                />
                <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-8">
                  {activeTask ? (
                    <>
                      <div className="w-20 h-20 border-4 border-secondary-container/30 border-t-secondary-container rounded-full animate-spin mb-6" />
                      <span className="text-secondary-container font-bold tracking-[0.2em] text-xs uppercase">Processing Neural Links</span>
                      <p className="text-white/40 text-[9px] mt-4 font-medium max-w-[200px]">
                        Mapping concepts in {activeTask.name}...
                      </p>
                    </>
                  ) : (
                    <>
                      <AutoAwesome className="text-secondary-container/40 text-6xl mb-4" />
                      <span className="text-white/40 font-bold tracking-widest text-xs uppercase">Engine Idle</span>
                    </>
                  )}
                </div>
              </div>
            </div>

            {/* Mountain Path Progress (Synced) */}
            <div className="glass-card rounded-3xl p-8">
              <h4 className="text-xs font-bold text-primary mb-6 uppercase tracking-widest">Mountain Path Progress</h4>
              <div className="flex items-center w-full px-4">
                <div className="flex flex-col items-center flex-1">
                  <div className={cn(
                    "w-10 h-10 rounded-full flex items-center justify-center transition-all",
                    currentFile?.progress && currentFile.progress >= 10 ? "bg-secondary-container text-primary shadow-lg ring-4 ring-secondary-container/20" : "bg-surface-container text-on-surface-variant opacity-40"
                  )}>
                    <Forest sx={{ fontSize: 18 }} />
                  </div>
                  <span className={cn("text-[10px] mt-3 font-bold uppercase", currentFile?.progress && currentFile.progress >= 10 ? "text-secondary-container" : "text-on-surface-variant opacity-40")}>Ingest</span>
                </div>
                <div className="h-0.5 flex-1 bg-surface-container/30 mx-[-4px]" />
                <div className="flex flex-col items-center flex-1">
                  <div className={cn(
                    "w-10 h-10 rounded-full flex items-center justify-center transition-all",
                    currentFile?.progress && currentFile.progress >= 50 ? "bg-secondary-container text-primary shadow-lg ring-4 ring-secondary-container/20" : "bg-surface-container text-on-surface-variant opacity-40"
                  )}>
                    <Shield sx={{ fontSize: 18 }} />
                  </div>
                  <span className={cn("text-[10px] mt-3 font-bold uppercase", currentFile?.progress && currentFile.progress >= 50 ? "text-secondary-container" : "text-on-surface-variant opacity-40")}>Validate</span>
                </div>
                <div className="h-0.5 flex-1 bg-surface-container/30 mx-[-4px]" />
                <div className="flex flex-col items-center flex-1">
                  <div className={cn(
                    "w-10 h-10 rounded-full flex items-center justify-center transition-all",
                    currentFile?.progress && currentFile.progress === 100 ? "bg-secondary-container text-primary shadow-lg ring-4 ring-secondary-container/20" : "bg-surface-container text-on-surface-variant opacity-40"
                  )}>
                    <AutoAwesome sx={{ fontSize: 18 }} />
                  </div>
                  <span className={cn("text-[10px] mt-3 font-bold uppercase", currentFile?.progress && currentFile.progress === 100 ? "text-secondary-container" : "text-on-surface-variant opacity-40")}>Complete</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

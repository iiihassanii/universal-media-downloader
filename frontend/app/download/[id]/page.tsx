"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { MediaItem } from "@/lib/types";
import AnalysisResult from "@/components/AnalysisResult";
export default function DownloadPage({ params }: { params: { id: string } }) {
  const [media, setMedia] = useState<MediaItem | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.media(params.id).then(setMedia).catch((e) => setErr(e.message)); }, [params.id]);
  if (err) return <p role="alert" className="text-red-600">{err}</p>;
  if (!media) return <div className="animate-pulse space-y-3"><div className="h-6 bg-slate-200 dark:bg-slate-800 rounded w-1/2" /><div className="h-40 bg-slate-200 dark:bg-slate-800 rounded" /></div>;
  return <AnalysisResult media={media} />;
}

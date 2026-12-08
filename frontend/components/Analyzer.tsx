"use client";
import { useEffect, useRef, useState } from "react";
import { api, ApiError, pollJob } from "@/lib/api";
import type { AnalysisJob, MediaItem } from "@/lib/types";
import { useApp } from "./Providers";
import ProgressTracker from "./ProgressTracker";
import AnalysisResult from "./AnalysisResult";

export default function Analyzer({ initial = "", onHistory }: { initial?: string; onHistory?: () => void }) {
  const { t, err } = useApp();
  const [url, setUrl] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [job, setJob] = useState<AnalysisJob | null>(null);
  const [media, setMedia] = useState<MediaItem | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [invalid, setInvalid] = useState(false);
  const runId = useRef(0);
  const resultRef = useRef<HTMLDivElement>(null);
  useEffect(() => { if (initial) setUrl(initial); }, [initial]);
  useEffect(() => { const h = (e: Event) => { const u = (e as CustomEvent<string>).detail; if (u) { setUrl(u); } }; window.addEventListener("umd-fill", h); return () => window.removeEventListener("umd-fill", h); }, []);

  async function submit(e?: React.FormEvent) {
    e?.preventDefault();
    const u = url.trim();
    if (!/^https?:\/\/\S+$/i.test(u)) { setInvalid(true); setError("invalid"); return; }
    const my = ++runId.current;
    setInvalid(false); setError(null); setMedia(null); setJob(null); setBusy(true);
    try {
      const j = await api.analyze(u);
      if (my !== runId.current) return;
      setJob(j);
      const hist: string[] = JSON.parse(localStorage.getItem("umd-history") || "[]");
      localStorage.setItem("umd-history", JSON.stringify([u, ...hist.filter((x) => x !== u)].slice(0, 8)));
      onHistory?.();
      const done = await pollJob<AnalysisJob>(j.id, "analysis", { timeoutMs: 150000, onUpdate: (x) => { if (my === runId.current) setJob(x); }, signal: { get cancelled() { return my !== runId.current; } } as { cancelled: boolean } });
      if (my !== runId.current) return;
      if (done.status !== "completed" || !done.media_id) { setError(done.error_code || "extraction_failed"); return; }
      const m = await api.media(done.media_id);
      if (my !== runId.current) return;
      setMedia(m);
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }), 50);
    } catch (e2) {
      if (my !== runId.current) return;
      setError(e2 instanceof ApiError ? e2.code : "network");
    } finally { if (my === runId.current) { setBusy(false); setJob(null); } }
  }
  async function paste() { try { const txt = await navigator.clipboard.readText(); if (txt) setUrl(txt.trim()); } catch { /* clipboard blocked */ } }
  function clear() { runId.current++; setUrl(""); setMedia(null); setError(null); setJob(null); setBusy(false); setInvalid(false); }

  return (
    <div className="w-full">
      <form onSubmit={submit} className="card p-3 sm:p-4">
        <div className="flex flex-col sm:flex-row gap-2">
          <div className="relative flex-1">
            <input value={url} onChange={(e) => setUrl(e.target.value)} type="url" inputMode="url" dir="ltr" autoComplete="off" spellCheck={false}
              placeholder="https://…" aria-label={t("paste")} aria-invalid={invalid} className="field pr-24 text-left" />
            <div className="absolute inset-y-0 right-2 flex items-center gap-1">
              {url ? <button type="button" onClick={clear} className="rounded-lg px-2 py-1 text-xs font-semibold text-slate-500 hover:text-slate-900 dark:hover:text-white">{t("clear")}</button>
                : <button type="button" onClick={paste} className="rounded-lg px-2 py-1 text-xs font-semibold text-violet-600 dark:text-violet-400">{t("pasteBtn")}</button>}
            </div>
          </div>
          <button disabled={busy} className="btn sm:min-w-32">{busy ? t("analyzing") : t("analyze")}</button>
        </div>
        {error && <p role="alert" className="mt-3 rounded-xl border border-red-300/60 bg-red-50 dark:border-red-400/30 dark:bg-red-500/10 px-3 py-2 text-sm text-red-700 dark:text-red-300">{error === "invalid" ? t("invalid") : err(error)}</p>}
      </form>
      {busy && <div className="card p-5 mt-4"><ProgressTracker status={job?.status ?? "queued"} kind="analysis" /></div>}
      <div ref={resultRef}>{media && <div className="mt-4"><AnalysisResult media={media} /></div>}</div>
    </div>
  );
}

"use client";
import { useEffect, useState } from "react";
import { useApp } from "./Providers";
const STEPS = ["queued", "preparing", "downloading", "processing", "completed"];
const ANALYZE_STEPS = ["queued", "running", "completed"];
export default function ProgressTracker({ status, progress = 0, kind = "download" }: { status: string; progress?: number; kind?: "analysis" | "download" }) {
  const { t } = useApp();
  const steps = kind === "analysis" ? ANALYZE_STEPS : STEPS;
  const idx = Math.max(0, steps.indexOf(status));
  const [secs, setSecs] = useState(0);
  useEffect(() => { setSecs(0); const iv = setInterval(() => setSecs((s) => s + 1), 1000); return () => clearInterval(iv); }, [kind]);
  const pct = status === "completed" ? 100 : kind === "analysis" ? Math.min(90, 12 + secs * 6) : Math.max(4, progress);
  return (
    <div className="w-full" role="status" aria-live="polite">
      <ol className="flex justify-between text-xs mb-2 gap-1">
        {steps.map((s, i) => <li key={s} className={i <= idx ? "text-violet-500 dark:text-violet-400 font-semibold" : "text-slate-400 dark:text-slate-500"}>{t(`step_${s}`)}</li>)}
      </ol>
      <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden"><div className="h-full rounded-full bg-gradient-to-r from-violet-500 to-fuchsia-500 transition-all duration-500" style={{ width: `${pct}%` }} /></div>
      <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 flex justify-between"><span>{secs >= 12 && status === "queued" ? t("slowStart") : ""}</span><span dir="ltr">{t("elapsed", { n: secs })}</span></p>
    </div>
  );
}

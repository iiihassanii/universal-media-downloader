"use client";
export default function ProgressTracker({ status, progress = 0, error }: { status: string; progress?: number; error?: string | null }) {
  const steps = ["queued", "preparing", "downloading", "processing", "completed"];
  const idx = steps.indexOf(status);
  return (
    <div className="w-full max-w-xl mx-auto">
      <div className="flex justify-between text-xs mb-2">{steps.map((s, i) => <span key={s} className={i <= idx ? "text-violet-600 font-semibold" : "text-slate-400"}>{s}</span>)}</div>
      <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden"><div className="h-full bg-violet-600 transition-all" style={{ width: `${status === "completed" ? 100 : progress}%` }} /></div>
      <p className="mt-2 text-sm text-slate-500">{status}{error ? ` — ${error}` : ""}</p>
    </div>
  );
}

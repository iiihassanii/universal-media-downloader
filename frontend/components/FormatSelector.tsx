"use client";
import { useState } from "react";
import type { MediaFormat } from "@/lib/types";
import { fmtSize } from "@/lib/types";
import { useApp } from "./Providers";
export default function FormatSelector({ formats, onSelect }: { formats: MediaFormat[]; onSelect: (f: MediaFormat) => void }) {
  const [sel, setSel] = useState<string | null>(null);
  const { t } = useApp();
  const videos = formats.filter((f) => f.type === "video");
  const audios = formats.filter((f) => f.type === "audio");
  const row = (f: MediaFormat) => (
    <button key={f.format_id} onClick={() => { setSel(f.format_id); onSelect(f); }}
      className={`w-full text-start rounded-xl border px-4 py-3 flex items-center justify-between gap-3 ${sel === f.format_id ? "border-violet-600 ring-2 ring-violet-200 dark:ring-violet-900 bg-violet-50 dark:bg-violet-950/40" : "border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900"}`}>
      <span><span className="font-semibold">{f.resolution || f.type}</span> <span className="text-sm text-slate-500">{f.container} · {f.codec || ""}</span></span>
      <span className="flex items-center gap-2 text-sm"><span className="rounded-full bg-slate-100 dark:bg-slate-800 px-2 py-0.5">{f.is_original ? t("original") : t("converted")}</span><span>{fmtSize(f.filesize)}</span></span>
    </button>
  );
  return (
    <div className="space-y-4">
      {videos.length > 0 && <section><h3 className="font-semibold mb-2">Video</h3><div className="space-y-2">{videos.map(row)}</div></section>}
      {audios.length > 0 && <section><h3 className="font-semibold mb-2">Audio</h3><div className="space-y-2">{audios.map(row)}</div></section>}
      {formats.length === 0 && <p className="text-slate-500">No formats were reported for this source.</p>}
    </div>
  );
}

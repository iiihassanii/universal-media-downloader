"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import type { DownloadJob, FormatKind, MediaFormat, MediaItem } from "@/lib/types";
import { fmtSize } from "@/lib/types";
import { api, ApiError, fileUrl, pollJob } from "@/lib/api";
import { canShareFiles, fetchAsFile, shareFiles } from "@/lib/share";
import { useApp } from "./Providers";
import ProgressTracker from "./ProgressTracker";

const kindOf = (f: MediaFormat): FormatKind => f.kind ?? (f.type === "audio" ? "audio" : f.has_audio === false ? "video_only" : "video_audio");

export function triggerDownload(href: string) {
  const a = document.createElement("a"); a.href = href; a.download = ""; a.rel = "noopener"; document.body.appendChild(a); a.click(); a.remove();
}

export default function FormatPicker({ media }: { media: MediaItem }) {
  const { t, err } = useApp();
  const groups = useMemo(() => {
    const g: Record<FormatKind, MediaFormat[]> = { video_audio: [], audio: [], video_only: [] };
    media.formats.forEach((f) => g[kindOf(f)].push(f));
    return g;
  }, [media.formats]);
  const order: FormatKind[] = ["video_audio", "audio", "video_only"];
  const available = order.filter((k) => groups[k].length);
  const [tab, setTab] = useState<FormatKind>(available[0] ?? "video_audio");
  const [sel, setSel] = useState<string>("");
  const [job, setJob] = useState<DownloadJob | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [doneId, setDoneId] = useState<string | null>(null);
  const [sharing, setSharing] = useState(false);
  const [shareOk, setShareOk] = useState(false);
  const run = useRef(0);
  useEffect(() => { setSel(groups[tab][0]?.format_id ?? ""); setJob(null); setError(null); setDoneId(null); }, [tab, groups]);
  // Only offer "Save to Photos" where the share sheet can really take a video/audio file
  // (iOS 15+ Safari, Chrome on Windows/Android); other browsers keep the plain download.
  useEffect(() => {
    try { setShareOk(canShareFiles([new File(["x"], "umd.mp4", { type: "video/mp4" })])); } catch { setShareOk(false); }
  }, []);
  if (available.length === 0) return null;

  const label = (f: MediaFormat) => {
    const k = kindOf(f);
    const parts: string[] = [];
    if (k === "audio") parts.push(f.format_id === "audio-mp3" ? t("mp3") : f.format_id === "audio-best" ? t("audioBest") : `${t("audioOrig")} ${f.container.toUpperCase()}`);
    else parts.push(f.resolution || f.container.toUpperCase());
    if (k !== "audio") parts.push(f.container.toUpperCase());
    if (f.bitrate && k === "audio" && f.is_original) parts.push(`${Math.round(f.bitrate)} kbps`);
    const s = fmtSize(f.filesize); if (s) parts.push(`${f.filesize && !f.is_original ? "~" : ""}${s}`);
    if (k === "video_only") parts.push(`🔇 ${t("noAudio")}`);
    return parts.join(" · ");
  };

  async function start() {
    const f = groups[tab].find((x) => x.format_id === sel); if (!f) return;
    const my = ++run.current; setBusy(true); setError(null); setDoneId(null);
    try {
      const j = await api.createDownload({ media_id: media.id, format_id: f.format_id, output_type: f.type, preserve_original: f.is_original });
      setJob(j);
      const done = await pollJob<DownloadJob>(j.id, "download", { timeoutMs: 720000, onUpdate: (x) => { if (my === run.current) setJob(x); } });
      if (my !== run.current) return;
      if (done.status !== "completed") { setError(done.error_code || "download_failed"); return; }
      setDoneId(done.id); triggerDownload(fileUrl(done.id));
    } catch (e) { if (my === run.current) setError(e instanceof ApiError ? e.code : "network"); }
    finally { if (my === run.current) setBusy(false); }
  }

  /** Send the finished file to the native share sheet ("Save Video" into Photos on iOS).
   *  Falls back to the normal download when the sheet cannot take the file. */
  async function saveToPhotos() {
    if (!doneId) return;
    setSharing(true); setError(null);
    try {
      const name = job?.files?.[0]?.name || "media";
      const f = await fetchAsFile(fileUrl(doneId), name);
      const shared = await shareFiles([f]);
      if (!shared) triggerDownload(fileUrl(doneId));
    } catch { triggerDownload(fileUrl(doneId)); }
    finally { setSharing(false); }
  }

  const tabLabel: Record<FormatKind, string> = { video_audio: t("tabVideoAudio"), audio: t("tabAudio"), video_only: `${t("tabVideoOnly")} · ${t("noAudio")}` };
  const icon: Record<FormatKind, string> = { video_audio: "🎬", audio: "🎧", video_only: "🔇" };
  return (
    <div className="space-y-4">
      <div role="tablist" aria-label={t("quality")} className="grid grid-cols-3 gap-1 rounded-xl bg-slate-100 dark:bg-white/5 p-1">
        {available.map((k) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} disabled={busy}
            className={`rounded-lg px-2 py-2 text-xs sm:text-sm font-semibold transition ${tab === k ? "bg-white dark:bg-violet-600 text-violet-700 dark:text-white shadow" : "text-slate-600 dark:text-slate-300 hover:bg-white/60 dark:hover:bg-white/10"}`}>
            <span aria-hidden>{icon[k]} </span>{tabLabel[k]}
          </button>
        ))}
      </div>
      {tab === "video_only" && <p className="rounded-xl border border-amber-300/60 bg-amber-50 dark:border-amber-400/30 dark:bg-amber-500/10 px-3 py-2 text-sm text-amber-800 dark:text-amber-200">🔇 {t("noAudioNote")}</p>}
      <div>
        <label htmlFor="fmt" className="block text-sm font-semibold mb-1.5">{t("quality")}</label>
        <select id="fmt" value={sel} onChange={(e) => setSel(e.target.value)} disabled={busy} className="field">
          {groups[tab].map((f, i) => <option key={f.format_id} value={f.format_id}>{label(f)}{i === 0 && tab !== "video_only" ? ` · ${t("best")}` : ""}</option>)}
        </select>
      </div>
      <button onClick={start} disabled={busy || !sel} className="btn w-full sm:w-auto">{busy ? t("preparing") : t("download")}</button>
      {busy && job && <ProgressTracker status={job.status} progress={job.progress ?? 0} />}
      {doneId && !busy && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-emerald-300/60 bg-emerald-50 dark:border-emerald-400/30 dark:bg-emerald-500/10 px-3 py-2 text-sm text-emerald-800 dark:text-emerald-200">
          <span>✓ {t("ready")}</span>
          <a href={fileUrl(doneId)} download className="btn-outline !py-1.5">{t("saveFile")}</a>
          {shareOk && <button onClick={saveToPhotos} disabled={sharing} className="btn-outline !py-1.5">{sharing ? t("preparingShare") : t("saveToPhotos")}</button>}
        </div>
      )}
      {doneId && !busy && shareOk && <p className="text-xs text-slate-500 dark:text-slate-400">{t("shareHint")}</p>}
      {error && (
        <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border border-red-300/60 bg-red-50 dark:border-red-400/30 dark:bg-red-500/10 px-3 py-2 text-sm text-red-700 dark:text-red-300">
          <span>{err(error)}</span><button onClick={start} className="btn-outline !py-1.5">{t("retry")}</button>
        </div>
      )}
    </div>
  );
}

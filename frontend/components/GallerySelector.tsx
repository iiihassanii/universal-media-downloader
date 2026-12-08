"use client";
import { useEffect, useRef, useState } from "react";
import type { DownloadJob, MediaImage } from "@/lib/types";
import { api, ApiError, fileUrl, imageUrl, pollJob } from "@/lib/api";
import { canShareFiles, fetchAsFile, shareFiles } from "@/lib/share";
import { useApp } from "./Providers";
import ProgressTracker from "./ProgressTracker";
import { triggerDownload } from "./FormatPicker";

export default function GallerySelector({ mediaId, images }: { mediaId: string; images: MediaImage[] }) {
  const { t, err } = useApp();
  const [selected, setSelected] = useState<Set<string>>(new Set(images.map((i) => i.id)));
  const [asZip, setAsZip] = useState(false);
  const [lightbox, setLightbox] = useState<MediaImage | null>(null);
  const [broken, setBroken] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [shareOk, setShareOk] = useState(false);
  const [job, setJob] = useState<DownloadJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const zipId = useRef<string | null>(null);
  const [zipDone, setZipDone] = useState<string | null>(null);
  const toggle = (id: string) => setSelected((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  // The native share sheet only supports files on some browsers (iOS 15+ Safari, Chrome on
  // Windows/Android). Probe with a real image File so the "Save to Photos" path only shows
  // where it can actually work; everywhere else we keep plain downloads.
  useEffect(() => {
    try { setShareOk(canShareFiles([new File(["x"], "umd.jpg", { type: "image/jpeg" })])); } catch { setShareOk(false); }
  }, []);

  async function zip(ids: string[]) {
    setBusy(true); setError(null); setNote(""); setZipDone(null);
    try {
      const j = await api.createDownload({ media_id: mediaId, download_type: "images", selected_image_ids: ids, delivery_mode: "zip", preserve_original: true });
      setJob(j);
      const done = await pollJob<DownloadJob>(j.id, "download", { timeoutMs: 300000, onUpdate: setJob });
      if (done.status !== "completed") { setError(done.error_code || "processing_failed"); return; }
      zipId.current = done.id; setZipDone(done.id); setNote(t("zipReady")); triggerDownload(fileUrl(done.id));
    } catch (e) { setError(e instanceof ApiError ? e.code : "network"); }
    finally { setBusy(false); }
  }
  async function individually(ids: string[]) {
    setError(null); setNote(t("savingMany", { n: ids.length }));
    for (const id of ids) { triggerDownload(imageUrl(mediaId, id, true)); await new Promise((r) => setTimeout(r, 450)); }
    if (ids.length === 1) setNote("");
  }

  /** Share sheet ("Save Image(s)" into Photos on iOS) for one image, with download fallback. */
  async function saveOne(img: MediaImage) {
    setError(null);
    if (!shareOk) { triggerDownload(imageUrl(mediaId, img.id, true)); return; }
    setSharing(true);
    try {
      const f = await fetchAsFile(imageUrl(mediaId, img.id), `image-${img.position + 1}`);
      const shared = await shareFiles([f]);
      if (!shared) triggerDownload(imageUrl(mediaId, img.id, true));
    } catch { triggerDownload(imageUrl(mediaId, img.id, true)); }
    finally { setSharing(false); }
  }

  /** Share the selected images together so the sheet offers "Save N Images" on iOS.
   *  Falls back to one-by-one downloads when sharing is unavailable or fails. */
  async function saveToPhotos(ids: string[]) {
    setSharing(true); setError(null); setNote("");
    try {
      const files: File[] = [];
      for (const id of ids) {
        const img = images.find((i) => i.id === id);
        if (!img) continue;
        files.push(await fetchAsFile(imageUrl(mediaId, id), `image-${img.position + 1}`));
      }
      const shared = await shareFiles(files);
      if (!shared) await individually(ids);
    } catch (e) { setError(e instanceof ApiError ? e.code : "network"); }
    finally { setSharing(false); }
  }
  const chosen = images.filter((i) => selected.has(i.id)).map((i) => i.id);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-semibold me-auto">{t("galleryTitle")} <span className="text-slate-500 dark:text-slate-400 font-normal text-sm" aria-live="polite">· {t("selectedOf", { a: selected.size, b: images.length })}</span></h3>
        <button onClick={() => setSelected(new Set(images.map((i) => i.id)))} className="btn-ghost">{t("selectAll")}</button>
        <button onClick={() => setSelected(new Set())} className="btn-ghost">{t("deselectAll")}</button>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3" role="group" aria-label={t("galleryTitle")}>
        {images.map((img) => {
          const on = selected.has(img.id);
          return (
            <div key={img.id} className={`group relative rounded-xl overflow-hidden border-2 transition ${on ? "border-violet-500" : "border-transparent opacity-70"} bg-slate-200 dark:bg-slate-800`}>
              <button onClick={() => toggle(img.id)} aria-pressed={on} aria-label={t("imageN", { n: img.position + 1 })} className="block w-full">
                {broken.has(img.id)
                  ? <div className="aspect-square grid place-items-center text-3xl text-slate-400">🖼️</div>
                  // eslint-disable-next-line @next/next/no-img-element
                  : <img src={imageUrl(mediaId, img.id)} alt={t("imageN", { n: img.position + 1 })} loading="lazy" onError={() => setBroken((b) => new Set(b).add(img.id))} className="w-full aspect-square object-cover" />}
              </button>
              <span className={`pointer-events-none absolute top-2 start-2 grid h-6 w-6 place-items-center rounded-full text-xs font-bold ${on ? "bg-violet-600 text-white" : "bg-black/50 text-white/80"}`}>{on ? "✓" : img.position + 1}</span>
              <div className="absolute bottom-2 end-2 flex gap-1">
                <button onClick={() => setLightbox(img)} className="rounded-full bg-black/60 text-white text-xs px-2.5 py-1 hover:bg-black/80">{t("preview")}</button>
                <button onClick={() => saveOne(img)} aria-label={`${t("saveImage")} ${img.position + 1}`} title={shareOk ? t("saveToPhotos") : t("saveImage")} className="grid h-7 w-7 place-items-center rounded-full bg-violet-600 text-white hover:bg-violet-700">{shareOk ? "⤴" : "↓"}</button>
              </div>
            </div>
          );
        })}
      </div>
      <div className="flex flex-col sm:flex-row sm:items-center gap-3">
        <button disabled={busy || sharing} onClick={() => zip(images.map((i) => i.id))} className="btn">{busy ? t("preparing") : t("downloadAll")}</button>
        <button disabled={busy || sharing || chosen.length === 0} onClick={() => (asZip ? zip(chosen) : individually(chosen))} className="btn-outline">{t("downloadSelected", { n: chosen.length })}</button>
        {shareOk && <button disabled={sharing || chosen.length === 0} onClick={() => saveToPhotos(chosen)} className="btn-outline">{sharing ? t("preparingShare") : t("saveToPhotos")}</button>}
        <label className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300"><input type="checkbox" checked={asZip} onChange={(e) => setAsZip(e.target.checked)} className="h-4 w-4 accent-violet-600" />{t("asZip")}</label>
      </div>
      {shareOk && <p className="text-xs text-slate-500 dark:text-slate-400">{t("shareHint")}</p>}
      {busy && job && <ProgressTracker status={job.status} progress={job.progress ?? 0} />}
      {note && <p className="text-sm text-slate-600 dark:text-slate-300">{note} {zipDone && <a className="underline font-semibold" href={fileUrl(zipDone)} download>{t("saveFile")}</a>}</p>}
      {error && <p role="alert" className="rounded-xl border border-red-300/60 bg-red-50 dark:border-red-400/30 dark:bg-red-500/10 px-3 py-2 text-sm text-red-700 dark:text-red-300">{err(error)}</p>}
      {lightbox && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 bg-black/85 flex items-center justify-center p-4" onClick={() => setLightbox(null)}>
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={imageUrl(mediaId, lightbox.id)} alt={t("imageN", { n: lightbox.position + 1 })} className="max-h-[85vh] max-w-full rounded-xl" />
          <button onClick={() => setLightbox(null)} className="absolute top-4 end-4 h-10 w-10 rounded-full bg-white/10 text-white text-2xl" aria-label={t("close")}>×</button>
        </div>
      )}
    </div>
  );
}

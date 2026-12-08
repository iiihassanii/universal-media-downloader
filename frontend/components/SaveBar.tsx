"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { canShareFiles, downloadBlob, extOf, isIOS } from "@/lib/share";
import { useApp } from "./Providers";

/** Shows finished files that are already in memory and saves them WITHOUT navigating the app window.
 *  iPhone: the native share sheet (Save to Photos / Save to Files), opened from a fresh tap so iOS allows it.
 *  The File is fully prepared before this bar appears, so the tap reaches navigator.share() synchronously
 *  and the user activation is never lost. A user dismissing the sheet (AbortError) is reported as a cancel,
 *  never as a failure; any real failure shows its actual error name so it can be diagnosed.
 *  Elsewhere: blob + download attribute (starts automatically once). Fallback on iOS when the sheet is
 *  unavailable: an in-page preview you can press and hold to save. */
export default function SaveBar({ files, auto = true }: { files: File[]; auto?: boolean }) {
  const { t } = useApp();
  const ios = useMemo(() => isIOS(), []);
  const [fallback, setFallback] = useState(false);
  const [msg, setMsg] = useState("");
  const [tech, setTech] = useState("");
  const [sharing, setSharing] = useState(false);
  const did = useRef<File[] | null>(null);
  const urls = useMemo(() => files.map((f) => URL.createObjectURL(f)), [files]);
  useEffect(() => () => urls.forEach((u) => URL.revokeObjectURL(u)), [urls]);

  async function save() {
    if (sharing) return; // iOS rejects a second navigator.share while a sheet is still open
    setMsg(""); setTech("");
    if (ios || (canShareFiles(files) && /Android/i.test(navigator.userAgent))) {
      if (canShareFiles(files)) {
        setSharing(true);
        try { await navigator.share({ files }); return; }
        catch (e) {
          const name = (e as Error)?.name || "Error";
          // Dismissing the sheet rejects with AbortError: the user chose to stop, nothing failed.
          if (name === "AbortError") { setMsg(t("shareCancelled")); return; }
          setFallback(true); setMsg(t("shareFailed")); setTech(name); return;
        } finally { setSharing(false); }
      }
      if (ios) { setFallback(true); setMsg(t("shareFailed")); setTech("canShare=false"); return; }
    }
    for (const f of files) { downloadBlob(f); await new Promise((r) => setTimeout(r, 400)); }
    if (files.length > 1) setMsg(t("savingMany", { n: files.length }));
  }
  useEffect(() => {
    if (!auto || ios || did.current === files) return;
    did.current = files; void save();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [files, auto, ios]);

  const single = files.length === 1 ? files[0] : null;
  const label = ios ? (files.length > 1 ? t("saveNToDevice", { n: files.length }) : t("saveToDevice")) : t("saveFile");
  return (
    <div className="space-y-3 rounded-xl border border-emerald-300/60 bg-emerald-50 dark:border-emerald-400/30 dark:bg-emerald-500/10 px-3 py-3 text-sm text-emerald-800 dark:text-emerald-200">
      <div className="flex flex-wrap items-center gap-3">
        <span>✓ {ios ? t("readyIos") : t("ready")}</span>
        <button onClick={save} disabled={sharing} className="btn !py-1.5">{sharing ? t("preparingShare") : label}</button>
        {ios && !fallback && <button onClick={() => setFallback(true)} className="btn-ghost">{t("showPreview")}</button>}
      </div>
      {ios && <p className="text-xs opacity-80">{t("shareHint")}</p>}
      {msg && <p role="status" className="text-xs">{msg}</p>}
      {tech && <p className="text-xs opacity-70" dir="ltr">{t("shareFailedTech", { reason: tech })}</p>}
      {fallback && (
        <div className="space-y-2">
          <p className="text-xs">{t("pressHold")}</p>
          <div className="grid grid-cols-2 gap-2">
            {files.map((f, i) => {
              const e = extOf(f.name);
              if (f.type.startsWith("image/")) return /* eslint-disable-next-line @next/next/no-img-element */ <img key={i} src={urls[i]} alt={f.name} className="w-full rounded-lg" />;
              if (f.type.startsWith("video/")) return <video key={i} src={urls[i]} controls playsInline preload="metadata" className={`w-full rounded-lg ${single ? "col-span-2" : ""}`} />;
              if (f.type.startsWith("audio/")) return <audio key={i} src={urls[i]} controls className="col-span-2 w-full" />;
              return <p key={i} className="col-span-2 text-xs" dir="ltr">{f.name} ({e || "file"})</p>;
            })}
          </div>
        </div>
      )}
    </div>
  );
}

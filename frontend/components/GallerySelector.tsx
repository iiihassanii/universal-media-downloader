"use client";
import { useState } from "react";
import type { MediaImage } from "@/lib/types";
import { useApp } from "./Providers";
export default function GallerySelector({ images, onDownload }: { images: MediaImage[]; onDownload: (ids: string[], mode: "individual" | "zip") => void }) {
  const [selected, setSelected] = useState<Set<string>>(new Set(images.map((i) => i.id)));
  const [mode, setMode] = useState<"individual" | "zip">("individual");
  const [lightbox, setLightbox] = useState<string | null>(null);
  const { t } = useApp();
  const toggle = (id: string) => setSelected((s) => { const n = new Set(s); n.has(id) ? n.delete(id) : n.add(id); return n; });
  return (
    <div>
      <div className="flex flex-wrap items-center gap-3 mb-3">
        <button onClick={() => setSelected(new Set(images.map((i) => i.id)))} className="rounded-full border px-3 py-1 text-sm">{t("selectAll")}</button>
        <button onClick={() => setSelected(new Set())} className="rounded-full border px-3 py-1 text-sm">{t("deselectAll")}</button>
        <span aria-live="polite" className="text-sm text-slate-500">{selected.size} of {images.length} {t("selected")}</span>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3" role="group" aria-label="Gallery">
        {images.map((img) => (
          <div key={img.id} className={`relative rounded-xl overflow-hidden border ${selected.has(img.id) ? "border-violet-600 ring-2 ring-violet-300" : "border-slate-200 dark:border-slate-800"}`}>
            <button onClick={() => toggle(img.id)} aria-pressed={selected.has(img.id)} aria-label={`Image ${img.position + 1}`} className="block w-full">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={img.url || `https://picsum.photos/seed/umd-${img.position}/600/600`} alt={`Image ${img.position + 1}`} className="w-full aspect-square object-cover" loading="lazy" />
            </button>
            <input type="checkbox" checked={selected.has(img.id)} onChange={() => toggle(img.id)} aria-label={`Select image ${img.position + 1}`} className="absolute top-2 start-2 h-5 w-5 accent-violet-600" />
            <button onClick={() => setLightbox(img.url || "")} className="absolute bottom-2 end-2 rounded-full bg-black/60 text-white text-xs px-2 py-1">Preview</button>
          </div>
        ))}
      </div>
      {lightbox && <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4" onClick={() => setLightbox(null)}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={lightbox} alt="Preview" className="max-h-[85vh] max-w-full rounded-xl" />
        <button onClick={() => setLightbox(null)} className="absolute top-4 end-4 text-white text-2xl" aria-label="Close">×</button>
      </div>}
      <fieldset className="mt-4 space-y-2">
        <legend className="text-sm font-semibold mb-1">Delivery</legend>
        <label className="flex gap-2 text-sm"><input type="radio" name="delivery" checked={mode === "individual"} onChange={() => setMode("individual")} className="accent-violet-600" />{t("individual")}</label>
        <label className="flex gap-2 text-sm"><input type="radio" name="delivery" checked={mode === "zip"} onChange={() => setMode("zip")} className="accent-violet-600" />{t("zip")}</label>
      </fieldset>
      <button disabled={selected.size === 0} onClick={() => onDownload([...selected], mode)} className="mt-4 rounded-xl bg-violet-600 hover:bg-violet-700 disabled:opacity-40 text-white font-semibold px-6 py-3">{t("download")} {selected.size} {selected.size === 1 ? "image" : "images"}</button>
    </div>
  );
}

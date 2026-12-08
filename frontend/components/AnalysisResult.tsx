"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import type { MediaItem, MediaFormat } from "@/lib/types";
import { api } from "@/lib/api";
import FormatSelector from "./FormatSelector";
import GallerySelector from "./GallerySelector";
import { useApp } from "./Providers";
export default function AnalysisResult({ media }: { media: MediaItem }) {
  const [msg, setMsg] = useState("");
  const router = useRouter(); const { t } = useApp();
  async function downloadFormat(f: MediaFormat) {
    setMsg("");
    try { const j = await api.createDownload({ media_id: media.id, format_id: f.format_id, output_type: f.type, preserve_original: f.is_original }); router.push(`/processing/${j.id}?kind=download`); }
    catch (e) { setMsg(e instanceof Error ? e.message : "error"); }
  }
  async function downloadImages(ids: string[], mode: "individual" | "zip") {
    setMsg("");
    try { const j = await api.createDownload({ media_id: media.id, download_type: "images", selected_image_ids: ids, delivery_mode: mode, preserve_original: true }); router.push(`/processing/${j.id}?kind=download`); }
    catch (e) { setMsg(e instanceof Error ? e.message : "error"); }
  }
  return (
    <div className="space-y-6">
      <div className="flex gap-4 items-start">
        {media.thumbnail && <img src={media.thumbnail} alt="" className="w-32 h-20 object-cover rounded-xl" />}
        <div><span className="text-xs font-semibold uppercase tracking-wide text-violet-600">{media.platform_name}</span>
          <h1 className="text-xl font-bold">{media.title}</h1>
          {media.duration ? <p className="text-sm text-slate-500">{Math.floor(media.duration / 60)}:{String(media.duration % 60).padStart(2, "0")}</p> : null}
          {media.description && <p className="text-sm text-slate-500 line-clamp-2 mt-1">{media.description}</p>}</div>
      </div>
      {media.subtitles && media.subtitles.length > 0 && <p className="text-sm">Subtitles: {media.subtitles.map((s) => s.lang).join(", ")}</p>}
      {media.images.length > 1 ? <GallerySelector images={media.images} onDownload={downloadImages} /> : <>
        <h2 className="font-semibold text-lg">{t("formats")}</h2>
        <FormatSelector formats={media.formats} onSelect={downloadFormat} />
      </>}
      {msg && <p role="alert" className="text-sm text-red-600">{msg}</p>}
    </div>
  );
}

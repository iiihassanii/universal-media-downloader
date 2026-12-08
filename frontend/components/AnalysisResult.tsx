"use client";
import { useState } from "react";
import type { MediaItem } from "@/lib/types";
import { fmtDuration } from "@/lib/types";
import FormatPicker from "./FormatPicker";
import GallerySelector from "./GallerySelector";
import { useApp } from "./Providers";

export default function AnalysisResult({ media }: { media: MediaItem }) {
  const { t } = useApp();
  const [imgOk, setImgOk] = useState(true);
  const hasImages = media.images.length > 0;
  const hasFormats = media.formats.length > 0;
  return (
    <section className="card p-4 sm:p-6 space-y-5" aria-label={media.title}>
      <div className="flex gap-4 items-start">
        {media.thumbnail && imgOk && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={media.thumbnail} alt="" referrerPolicy="no-referrer" onError={() => setImgOk(false)} className="w-28 sm:w-40 aspect-video object-cover rounded-xl bg-slate-200 dark:bg-slate-800 shrink-0" />
        )}
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="chip bg-violet-100 text-violet-700 dark:bg-violet-500/20 dark:text-violet-300">{media.platform_name}</span>
            {media.duration ? <span className="text-xs text-slate-500 dark:text-slate-400" dir="ltr">{fmtDuration(media.duration)}</span> : null}
            {hasImages && <span className="text-xs text-slate-500 dark:text-slate-400">{media.images.length === 1 ? t("imageOne") : t("imagesCount", { n: media.images.length })}</span>}
          </div>
          <h2 className="text-lg sm:text-xl font-bold mt-1 break-words">{media.title}</h2>
          {media.description && <p className="text-sm text-slate-500 dark:text-slate-400 line-clamp-2 mt-1 break-words">{media.description}</p>}
        </div>
      </div>
      {hasImages && <GallerySelector mediaId={media.id} images={media.images} />}
      {hasImages && media.formats.some((f) => f.kind !== "audio" && f.type !== "audio") && <p className="text-sm text-slate-500 dark:text-slate-400">{t("mixedNote")}</p>}
      {hasFormats && <FormatPicker media={media} />}
      {!hasImages && !hasFormats && <p className="text-slate-500">{t("noFormats")}</p>}
      {media.subtitles && media.subtitles.length > 0 && <p className="text-xs text-slate-500 dark:text-slate-400">{t("subtitles")}: {media.subtitles.map((s) => s.lang).join(", ")}</p>}
    </section>
  );
}

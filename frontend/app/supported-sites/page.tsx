"use client";
import { PLATFORMS_NOTE } from "@/lib/platforms";
import { useApp } from "@/components/Providers";
export default function Page() {
  const { lang, t } = useApp();
  return <div className="space-y-4"><h1 className="text-3xl font-bold">{t("navSupported")}</h1><p className="text-slate-600 dark:text-slate-300 max-w-2xl">{lang === "ar" ? "دعم بأفضل جهد عبر محرك yt-dlp. تغيّر المنصات صفحاتها وحمايتها باستمرار فلا يوجد دعم مضمون. لا يمكن تنزيل المحتوى الخاص أو الذي يحتاج تسجيل دخول أو المحمي بـ DRM أو المحذوف." : "Best-effort support through the yt-dlp extraction engine. Platforms change their pages and protections often, so support is never guaranteed. Private, login-only, DRM-protected or deleted content cannot be downloaded."}</p><ul className="grid sm:grid-cols-2 gap-3">{PLATFORMS_NOTE.map((p) => <li key={p} className="card p-4 font-semibold">{p}</li>)}</ul></div>;
}

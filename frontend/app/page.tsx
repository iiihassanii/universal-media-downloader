"use client";
import { useEffect, useState } from "react";
import UrlInput from "@/components/UrlInput";
import { api } from "@/lib/api";
import type { Platform } from "@/lib/types";
import { useApp } from "@/components/Providers";
export default function Home() {
  const { t } = useApp();
  const [platforms, setPlatforms] = useState<Platform[]>([]);
  const [history, setHistory] = useState<string[]>([]);
  useEffect(() => { api.platforms().then((r) => setPlatforms(r.platforms)).catch(() => {}); setHistory(JSON.parse(localStorage.getItem("umd-history") || "[]")); }, []);
  return (
    <div className="space-y-12">
      <section className="text-center space-y-4 pt-6">
        <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight">Download media, <span className="text-violet-600">the honest way.</span></h1>
        <p className="text-lg text-slate-500 max-w-2xl mx-auto">{t("tagline")}</p>
        <UrlInput />
        <p className="text-xs text-slate-400">No account. No permanent storage. Only content you own or are allowed to download. No DRM bypass.</p>
      </section>
      <section><h2 className="text-xl font-bold mb-3">{t("supported")}</h2>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">{platforms.map((p) => <div key={p.slug} className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 text-center font-semibold">{p.name}</div>)}</div>
        <p className="text-sm text-slate-500 mt-2">Best-effort support via yt-dlp — availability varies by platform and is not guaranteed.</p></section>
      <section><h2 className="text-xl font-bold mb-3">{t("how")}</h2>
        <ol className="grid sm:grid-cols-4 gap-3">{["Paste or share a link", "We analyze the source", "Pick a real format or images", "Download before it expires"].map((s, i) => <li key={s} className="rounded-xl border p-4 bg-white dark:bg-slate-900"><span className="text-violet-600 font-bold">{i + 1}.</span> {s}</li>)}</ol></section>
      {history.length > 0 && <section><h2 className="text-xl font-bold mb-3">Recent (this device only)</h2><ul className="space-y-1 text-sm">{history.map((u) => <li key={u} className="truncate text-slate-500" dir="ltr">{u}</li>)}</ul></section>}
      <section><h2 className="text-xl font-bold mb-3">{t("faq")}</h2>
        <details className="rounded-xl border p-4 bg-white dark:bg-slate-900 mb-2"><summary className="font-semibold cursor-pointer">Is it free? Do I need an account?</summary><p className="text-sm text-slate-500 mt-2">Free at launch, no account required.</p></details>
        <details className="rounded-xl border p-4 bg-white dark:bg-slate-900"><summary className="font-semibold cursor-pointer">How long are files kept?</summary><p className="text-sm text-slate-500 mt-2">Temporary only — jobs and files expire (about 1 hour) and are deleted automatically.</p></details></section>
    </div>
  );
}

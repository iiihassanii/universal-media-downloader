"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { useApp } from "./Providers";
export default function UrlInput({ initial = "" }: { initial?: string }) {
  const [url, setUrl] = useState(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const router = useRouter(); const { t } = useApp();
  async function submit(e?: React.FormEvent) {
    e?.preventDefault();
    const u = url.trim();
    if (!/^https?:\/\/.+/.test(u)) { setError(t("invalid")); return; }
    setError(""); setBusy(true);
    try {
      const job = await api.analyze(u);
      const hist = JSON.parse(localStorage.getItem("umd-history") || "[]");
      localStorage.setItem("umd-history", JSON.stringify([u, ...hist.filter((x: string) => x !== u)].slice(0, 10)));
      router.push(`/processing/${job.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "error");
    } finally { setBusy(false); }
  }
  return (
    <form onSubmit={submit} className="w-full max-w-2xl mx-auto">
      <div className="flex flex-col sm:flex-row gap-2">
        <input value={url} onChange={(e) => setUrl(e.target.value)} type="url" inputMode="url" dir="ltr"
          placeholder="https://…" aria-label={t("paste")}
          className="flex-1 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-4 py-3 text-base outline-none focus:ring-2 focus:ring-violet-500" />
        <button disabled={busy} className="rounded-xl bg-violet-600 hover:bg-violet-700 disabled:opacity-50 text-white font-semibold px-6 py-3">{busy ? "…" : t("analyze")}</button>
      </div>
      {error && <p role="alert" className="mt-2 text-sm text-red-600">{error}</p>}
    </form>
  );
}

"use client";
import { useCallback, useEffect, useState } from "react";
import Analyzer from "@/components/Analyzer";
import { api } from "@/lib/api";
import type { Platform } from "@/lib/types";
import { useApp } from "@/components/Providers";
export default function Home() {
  const { t } = useApp();
  const [platforms, setPlatforms] = useState<Platform[]>([]);
  const [history, setHistory] = useState<string[]>([]);
  const loadHistory = useCallback(() => { try { setHistory(JSON.parse(localStorage.getItem("umd-history") || "[]")); } catch { setHistory([]); } }, []);
  useEffect(() => { api.platforms().then((r) => setPlatforms(r.platforms.filter((p) => p.slug !== "direct"))).catch(() => {}); loadHistory(); }, [loadHistory]);
  const fill = (u: string) => window.dispatchEvent(new CustomEvent("umd-fill", { detail: u }));
  return (
    <div className="space-y-14">
      <section className="text-center space-y-4 pt-2">
        <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight text-balance">{t("heroA")} <span className="bg-gradient-to-r from-violet-500 to-fuchsia-500 bg-clip-text text-transparent">{t("heroB")}</span></h1>
        <p className="text-base sm:text-lg text-slate-600 dark:text-slate-300 max-w-2xl mx-auto">{t("tagline")}</p>
        <p className="text-xs text-slate-500 dark:text-slate-400 max-w-xl mx-auto">{t("legalLine")}</p>
        <div className="pt-2 text-start"><Analyzer onHistory={loadHistory} /></div>
        {history.length > 0 && (
          <div className="text-start pt-2">
            <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 mb-1.5"><span>{t("recent")}</span><button onClick={() => { localStorage.removeItem("umd-history"); setHistory([]); }} className="underline">{t("clearHistory")}</button></div>
            <ul className="flex flex-wrap gap-2">{history.slice(0, 5).map((u) => <li key={u}><button onClick={() => fill(u)} dir="ltr" className="btn-ghost max-w-[16rem] truncate !py-1 text-xs">{u.replace(/^https?:\/\/(www\.)?/, "")}</button></li>)}</ul>
          </div>
        )}
      </section>
      <section>
        <h2 className="text-xl font-bold mb-3">{t("supported")}</h2>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">{platforms.map((p) => <div key={p.slug} className="card px-3 py-4 text-center font-semibold text-sm">{p.name}</div>)}</div>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-2">{t("supportedNote")}</p>
      </section>
      <section>
        <h2 className="text-xl font-bold mb-3">{t("how")}</h2>
        <ol className="grid sm:grid-cols-4 gap-3">{["how1", "how2", "how3", "how4"].map((k, i) => <li key={k} className="card p-4 text-sm"><span className="mb-2 grid h-7 w-7 place-items-center rounded-full bg-violet-100 text-violet-700 dark:bg-violet-500/20 dark:text-violet-300 font-bold">{i + 1}</span>{t(k)}</li>)}</ol>
      </section>
      <section>
        <h2 className="text-xl font-bold mb-3">{t("faq")}</h2>
        <div className="space-y-2">{[["faqFreeQ", "faqFreeA"], ["faqKeepQ", "faqKeepA"], ["faqNoAudioQ", "faqNoAudioA"]].map(([q, a]) => (
          <details key={q} className="card p-4"><summary className="font-semibold cursor-pointer">{t(q)}</summary><p className="text-sm text-slate-600 dark:text-slate-400 mt-2">{t(a)}</p></details>))}</div>
      </section>
    </div>
  );
}

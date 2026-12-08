"use client";
import { useApp } from "./Providers";
export default function LanguageToggle() {
  const { lang, setLang } = useApp();
  return <button onClick={() => setLang(lang === "en" ? "ar" : "en")} aria-label="Toggle language" className="rounded-full border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-sm font-semibold">{lang === "en" ? "العربية" : "English"}</button>;
}

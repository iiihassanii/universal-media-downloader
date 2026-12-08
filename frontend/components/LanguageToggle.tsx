"use client";
import { useApp } from "./Providers";
export default function LanguageToggle() {
  const { lang, setLang } = useApp();
  return <button onClick={() => setLang(lang === "en" ? "ar" : "en")} aria-label="Toggle language" className="btn-ghost h-10 font-semibold">{lang === "en" ? "العربية" : "English"}</button>;
}

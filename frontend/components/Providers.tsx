"use client";
import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { Lang, STRINGS } from "@/lib/types";
type Vars = Record<string, string | number>;
interface Ctx { lang: Lang; setLang: (l: Lang) => void; theme: string; setTheme: (t: string) => void; t: (k: string, v?: Vars) => string; err: (code?: string | null) => string; }
const Ctx = createContext<Ctx>({ lang: "en", setLang: () => {}, theme: "dark", setTheme: () => {}, t: (k) => k, err: () => "" });
export const useApp = () => useContext(Ctx);
export default function Providers({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [theme, setThemeState] = useState("dark");
  useEffect(() => {
    const l = (localStorage.getItem("umd-lang") as Lang) || (navigator.language?.startsWith("ar") ? "ar" : "en");
    const th = localStorage.getItem("umd-theme") || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
    setLangState(l === "ar" ? "ar" : "en"); setThemeState(th);
  }, []);
  const setLang = (l: Lang) => { setLangState(l); localStorage.setItem("umd-lang", l); document.documentElement.lang = l; document.documentElement.dir = l === "ar" ? "rtl" : "ltr"; };
  const setTheme = (t: string) => { setThemeState(t); localStorage.setItem("umd-theme", t); document.documentElement.classList.toggle("dark", t === "dark"); };
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr"; }, [lang]);
  useEffect(() => { document.documentElement.classList.toggle("dark", theme === "dark"); }, [theme]);
  const t = (k: string, v?: Vars) => {
    let s = STRINGS[lang][k] ?? STRINGS.en[k] ?? k;
    if (v) for (const [a, b] of Object.entries(v)) s = s.replace(`{${a}}`, String(b));
    return s;
  };
  const err = (code?: string | null) => { const k = `err_${code || "unknown"}`; return STRINGS[lang][k] ?? STRINGS.en[k] ?? (STRINGS[lang].err_unknown); };
  return <Ctx.Provider value={{ lang, setLang, theme, setTheme, t, err }}>{children}</Ctx.Provider>;
}

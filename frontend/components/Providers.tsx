"use client";
import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { Lang, STRINGS } from "@/lib/types";
const Ctx = createContext<{ lang: Lang; setLang: (l: Lang) => void; theme: string; setTheme: (t: string) => void; t: (k: string) => string }>({ lang: "en", setLang: () => {}, theme: "light", setTheme: () => {}, t: (k) => k });
export const useApp = () => useContext(Ctx);
export default function Providers({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  const [theme, setThemeState] = useState("light");
  useEffect(() => {
    const l = (localStorage.getItem("umd-lang") as Lang) || "en";
    const th = localStorage.getItem("umd-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    setLangState(l); setThemeState(th);
  }, []);
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr"; localStorage.setItem("umd-lang", lang); }, [lang]);
  useEffect(() => { document.documentElement.classList.toggle("dark", theme === "dark"); localStorage.setItem("umd-theme", theme); }, [theme]);
  const t = (k: string) => STRINGS[lang][k] ?? k;
  return <Ctx.Provider value={{ lang, setLang: setLangState, theme, setTheme: setThemeState, t }}>{children}</Ctx.Provider>;
}

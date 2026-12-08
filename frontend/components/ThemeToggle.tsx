"use client";
import { useApp } from "./Providers";
export default function ThemeToggle() {
  const { theme, setTheme } = useApp();
  return <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label="Toggle theme" className="rounded-full border border-slate-300 dark:border-slate-700 px-3 py-1.5 text-sm">{theme === "dark" ? "☀️ Light" : "🌙 Dark"}</button>;
}

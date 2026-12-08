"use client";
import Link from "next/link";
import ThemeToggle from "./ThemeToggle";
import LanguageToggle from "./LanguageToggle";
import { useApp } from "./Providers";
export default function SiteHeader() {
  const { t } = useApp();
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 dark:border-white/10 bg-white/80 dark:bg-[#070914]/80 backdrop-blur">
      <div className="max-w-4xl mx-auto px-3 sm:px-4 h-16 flex items-center justify-between gap-3">
        <Link href="/" className="flex min-w-0 items-center gap-2 font-bold text-base sm:text-lg whitespace-nowrap">
          <span aria-hidden className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-violet-600 to-fuchsia-600 text-white">↓</span>
          <span className="truncate"><span className="hidden sm:inline">Universal </span><span className="text-violet-600 dark:text-violet-400">Media <span className="hidden min-[400px]:inline">Downloader</span></span></span>
        </Link>
        <nav className="hidden md:flex gap-5 text-sm text-slate-600 dark:text-slate-300">
          <Link href="/supported-sites" className="hover:text-violet-500">{t("navSupported")}</Link>
          <Link href="/faq" className="hover:text-violet-500">{t("navFaq")}</Link>
          <Link href="/about" className="hover:text-violet-500">{t("navAbout")}</Link>
        </nav>
        <div className="flex gap-2 shrink-0"><LanguageToggle /><ThemeToggle /></div>
      </div>
    </header>
  );
}

"use client";
import Link from "next/link";
import { useApp } from "./Providers";
export default function SiteFooter() {
  const { t } = useApp();
  return (
    <footer className="border-t border-slate-200 dark:border-white/10 py-6 text-sm text-slate-500 dark:text-slate-400">
      <div className="max-w-4xl mx-auto px-4 flex flex-wrap gap-3 justify-between">
        <span>{t("footerTemp")}</span>
        <span className="flex gap-4"><Link href="/terms">{t("terms")}</Link><Link href="/privacy">{t("privacy")}</Link><Link href="/faq">{t("faq")}</Link></span>
      </div>
    </footer>
  );
}

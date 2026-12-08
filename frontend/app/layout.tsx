import type { Metadata, Viewport } from "next";
import Link from "next/link";
import "./globals.css";
import Providers from "@/components/Providers";
import ThemeToggle from "@/components/ThemeToggle";
import LanguageToggle from "@/components/LanguageToggle";
export const metadata: Metadata = { title: "Universal Media Downloader", description: "Paste a link, analyze, download the media you are allowed to save.", manifest: "/manifest.webmanifest" };
export const viewport: Viewport = { themeColor: "#7c3aed" };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en"><body>
      <Providers>
        <header className="sticky top-0 z-40 border-b border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-950/90 backdrop-blur">
          <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
            <Link href="/" className="font-bold text-lg">⬇️ Universal <span className="text-violet-600">Media Downloader</span></Link>
            <nav className="hidden md:flex gap-4 text-sm"><Link href="/supported-sites">Supported sites</Link><Link href="/faq">FAQ</Link><Link href="/about">About</Link></nav>
            <div className="flex gap-2"><LanguageToggle /><ThemeToggle /></div>
          </div>
        </header>
        <main className="max-w-5xl mx-auto px-4 py-8">{children}</main>
        <footer className="border-t border-slate-200 dark:border-slate-800 py-6 text-sm text-slate-500">
          <div className="max-w-5xl mx-auto px-4 flex flex-wrap gap-4 justify-between">
            <span>Temporary files only — downloads expire automatically.</span>
            <span className="flex gap-4"><Link href="/terms">Terms</Link><Link href="/privacy">Privacy</Link><Link href="/faq">FAQ</Link></span>
          </div>
        </footer>
      </Providers>
      <script dangerouslySetInnerHTML={{ __html: `if('serviceWorker' in navigator){window.addEventListener('load',()=>{navigator.serviceWorker.register('/sw.js').catch(()=>{})})}` }} />
    </body></html>
  );
}

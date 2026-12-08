import type { Metadata, Viewport } from "next";
import "./globals.css";
import Providers from "@/components/Providers";
import SiteHeader from "@/components/SiteHeader";
import SiteFooter from "@/components/SiteFooter";
export const metadata: Metadata = {
  title: "Universal Media Downloader",
  description: "Paste a link, analyze, download the media you are allowed to save.",
  manifest: "/manifest.webmanifest",
  applicationName: "Universal Media Downloader",
  icons: {
    icon: [
      { url: "/favicon-16x16.png", sizes: "16x16", type: "image/png" },
      { url: "/favicon-32x32.png", sizes: "32x32", type: "image/png" },
      { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { url: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
    shortcut: ["/favicon.ico"],
    apple: [{ url: "/icons/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
  },
  appleWebApp: { capable: true, statusBarStyle: "default", title: "Media DL" },
};
export const viewport: Viewport = { themeColor: "#7c3aed", width: "device-width", initialScale: 1 };
// Runs before first paint so the saved theme and language apply with no flash.
const INIT = `try{var d=document.documentElement,t=localStorage.getItem('umd-theme')||(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'),l=localStorage.getItem('umd-lang')||(navigator.language&&navigator.language.indexOf('ar')==0?'ar':'en');d.classList.toggle('dark',t==='dark');d.lang=l;d.dir=l==='ar'?'rtl':'ltr'}catch(e){}`;
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: INIT }} /></head>
      <body>
        <Providers>
          <SiteHeader />
          <main className="relative">
            <div className="bg-glow pointer-events-none absolute inset-x-0 top-0 h-96" aria-hidden />
            <div className="relative max-w-4xl mx-auto px-4 py-8 sm:py-12">{children}</div>
          </main>
          <SiteFooter />
        </Providers>
        <script dangerouslySetInnerHTML={{ __html: `if('serviceWorker' in navigator){window.addEventListener('load',()=>{navigator.serviceWorker.register('/sw.js').catch(()=>{})})}` }} />
      </body>
    </html>
  );
}

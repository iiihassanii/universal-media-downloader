"use client";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import UrlInput from "@/components/UrlInput";
function ShareInner() {
  const sp = useSearchParams();
  const [url, setUrl] = useState("");
  useEffect(() => {
    const u = sp.get("url") || "";
    const text = sp.get("text") || "";
    const found = u || (text.match(/https?:\/\/\S+/) || [])[0] || "";
    setUrl(found.replace(/["'<>]/g, ""));
  }, [sp]);
  return <div className="space-y-4"><h1 className="text-2xl font-bold">Shared link</h1><p className="text-slate-500">Review the link, then tap Analyze — nothing downloads automatically.</p><UrlInput initial={url} /></div>;
}
export default function SharePage() { return <Suspense><ShareInner /></Suspense>; }

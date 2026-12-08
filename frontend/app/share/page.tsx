"use client";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Analyzer from "@/components/Analyzer";
function ShareInner() {
  const sp = useSearchParams();
  const [url, setUrl] = useState("");
  useEffect(() => {
    const u = sp.get("url") || ""; const text = sp.get("text") || "";
    const found = u || (text.match(/https?:\/\/\S+/) || [])[0] || "";
    setUrl(found.replace(/["'<>]/g, ""));
  }, [sp]);
  return <Analyzer initial={url} />;
}
export default function SharePage() { return <Suspense><ShareInner /></Suspense>; }

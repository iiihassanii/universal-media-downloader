"use client";
import { useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { api, pollJob } from "@/lib/api";
import ProgressTracker from "@/components/ProgressTracker";
export default function ProcessingPage({ params }: { params: { id: string } }) {
  const kind = useSearchParams().get("kind") || "analysis";
  const router = useRouter();
  const [status, setStatus] = useState("queued");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const j = await pollJob(params.id, kind === "download", 120000);
        if (!alive) return;
        setStatus(j.status); setProgress(j.progress ?? 100); setError(j.error_code ?? null);
        if (j.status === "completed") {
          if (kind === "analysis" && (j as { media_id?: string }).media_id) router.push(`/download/${(j as { media_id: string }).media_id}`);
        }
      } catch { if (alive) { setStatus("failed"); setError("timeout"); } }
    })();
    const iv = setInterval(async () => { try { const j = kind === "download" ? await api.download(params.id) : await api.job(params.id); if (alive) { setStatus(j.status); setProgress(j.progress ?? 0); } } catch {} }, 2000);
    return () => { alive = false; clearInterval(iv); };
  }, [params.id, kind, router]);
  return (
    <div className="text-center space-y-6 pt-10">
      <h1 className="text-2xl font-bold">{kind === "download" ? "Preparing your download" : "Analyzing link"}</h1>
      <ProgressTracker status={status} progress={progress} error={error} />
      {status === "completed" && kind === "download" && <a className="inline-block rounded-xl bg-violet-600 text-white font-semibold px-6 py-3" href={`/api/v1/downloads/${params.id}/file`}>Download file</a>}
      {status === "failed" && <p className="text-red-600">Failed: {error || "unknown error"}. Try another link or retry.</p>}
      {status === "failed" && <button onClick={() => router.push("/")} className="rounded-xl border px-6 py-3">Back home</button>}
    </div>
  );
}

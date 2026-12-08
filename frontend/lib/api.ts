import type { AnalysisJob, DownloadJob, MediaItem, Platform } from "./types";
const BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";
async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${BASE}${path}`, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers || {}) } });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((data as { detail?: { error_code?: string } }).detail?.error_code || `http_${r.status}`);
  return data as T;
}
export const api = {
  analyze: (url: string) => req<AnalysisJob>("/analyze", { method: "POST", body: JSON.stringify({ url }) }),
  job: (id: string) => req<AnalysisJob>(`/jobs/${id}`),
  media: (id: string) => req<MediaItem>(`/media/${id}`),
  formats: (id: string) => req<{ formats: MediaItem["formats"] }>(`/media/${id}/formats`),
  createDownload: (body: Record<string, unknown>) => req<DownloadJob>("/downloads", { method: "POST", body: JSON.stringify(body) }),
  download: (id: string) => req<DownloadJob>(`/downloads/${id}`),
  cancelDownload: (id: string) => req(`/downloads/${id}`, { method: "DELETE" }),
  platforms: () => req<{ platforms: Platform[] }>("/platforms"),
  health: () => req<{ status: string }>("/health"),
};
export async function pollJob(id: string, isDownload = false, timeoutMs = 60000): Promise<AnalysisJob | DownloadJob> {
  const start = Date.now();
  for (;;) {
    const j = isDownload ? await api.download(id) : await api.job(id);
    if (["completed", "failed", "cancelled", "expired"].includes(j.status)) return j;
    if (Date.now() - start > timeoutMs) throw new Error("timeout");
    await new Promise((r) => setTimeout(r, 1500));
  }
}

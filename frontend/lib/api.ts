import type { AnalysisJob, DownloadJob, MediaItem, Platform } from "./types";
export const BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export class ApiError extends Error {
  code: string;
  constructor(code: string) { super(code); this.code = code; }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let r: Response;
  try {
    r = await fetch(`${BASE}${path}`, { ...init, cache: "no-store", headers: { "Content-Type": "application/json", ...(init?.headers || {}) } });
  } catch { throw new ApiError("network"); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new ApiError((data as { detail?: { error_code?: string } }).detail?.error_code || `http_${r.status}`);
  return data as T;
}
export const api = {
  analyze: (url: string) => req<AnalysisJob>("/analyze", { method: "POST", body: JSON.stringify({ url }) }),
  job: (id: string) => req<AnalysisJob>(`/jobs/${id}`),
  media: (id: string) => req<MediaItem>(`/media/${id}`),
  createDownload: (body: Record<string, unknown>) => req<DownloadJob>("/downloads", { method: "POST", body: JSON.stringify(body) }),
  download: (id: string) => req<DownloadJob>(`/downloads/${id}`),
  cancelDownload: (id: string) => req(`/downloads/${id}`, { method: "DELETE" }),
  platforms: () => req<{ platforms: Platform[] }>("/platforms"),
  health: () => req<{ status: string }>("/health"),
};
export const fileUrl = (jobId: string, name?: string) => `${BASE}/downloads/${jobId}/file${name ? `?file=${encodeURIComponent(name)}` : ""}`;
export const imageUrl = (mediaId: string, imageId: string, download = false) => `${BASE}/media/${mediaId}/images/${imageId}${download ? "?download=1" : ""}`;

const TERMINAL = ["completed", "failed", "cancelled", "expired"];
/** Poll a job until it ends. Transient network errors are retried (5 in a row allowed); the caller
 *  sees every status through onUpdate, so a stuck "queued" is visible instead of silent. */
export async function pollJob<T extends AnalysisJob | DownloadJob>(id: string, kind: "analysis" | "download", opts: { timeoutMs?: number; onUpdate?: (j: T) => void; signal?: { cancelled: boolean } } = {}): Promise<T> {
  const start = Date.now(); const timeoutMs = opts.timeoutMs ?? 180000;
  let fails = 0;
  for (;;) {
    if (opts.signal?.cancelled) throw new ApiError("cancelled");
    try {
      const j = (kind === "download" ? await api.download(id) : await api.job(id)) as T;
      fails = 0; opts.onUpdate?.(j);
      if (TERMINAL.includes(j.status)) return j;
    } catch (e) {
      const code = e instanceof ApiError ? e.code : "network";
      if (code === "job_not_found" || code === "download_not_found" || code === "rate_limited" || ++fails >= 5) throw new ApiError(code === "download_not_found" ? "job_not_found" : code);
    }
    if (Date.now() - start > timeoutMs) throw new ApiError("timeout");
    await new Promise((r) => setTimeout(r, 1000));
  }
}

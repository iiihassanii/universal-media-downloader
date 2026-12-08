// Save media through the native share sheet (Web Share API Level 2).
// On iOS Safari this is what surfaces "Save Image" / "Save Video" straight into the
// Photos library. Everywhere else the callers fall back to a normal download.

export function canShareFiles(files?: File[]): boolean {
  if (typeof navigator === "undefined" || typeof navigator.canShare !== "function") return false;
  try {
    return files ? navigator.canShare({ files }) : navigator.canShare({ text: "test" });
  } catch {
    return false;
  }
}

const EXT_BY_TYPE: Record<string, string> = {
  "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif",
  "video/mp4": "mp4", "video/webm": "webm", "video/quicktime": "mov",
  "audio/mpeg": "mp3", "audio/mp4": "m4a", "audio/webm": "weba", "audio/ogg": "ogg",
};

const TYPE_BY_EXT: Record<string, string> = {
  jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", webp: "image/webp", gif: "image/gif", heic: "image/heic", avif: "image/avif",
  mp4: "video/mp4", webm: "video/webm", mov: "video/quicktime", mkv: "video/x-matroska",
  mp3: "audio/mpeg", m4a: "audio/mp4", aac: "audio/aac", ogg: "audio/ogg", opus: "audio/ogg", wav: "audio/wav", flac: "audio/flac", weba: "audio/webm",
  zip: "application/zip",
};
export const extOf = (name: string) => (name.match(/\.([a-z0-9]{2,5})$/i)?.[1] || "").toLowerCase();

/** Codecs/containers an iPhone cannot play (no preview, Photos refuses them). */
export function isIosUnfriendly(container?: string | null, codec?: string | null): boolean {
  const c = (container || "").toLowerCase();
  const v = (codec || "").toLowerCase();
  if (c === "webm" || c === "mkv" || c === "opus") return true;
  return /vp0?8|vp0?9|vp09|av0?1|av01|opus|theora/.test(v);
}

/** iPhone / iPad (including iPadOS that reports as a Mac). */
export function isIOS(): boolean {
  if (typeof navigator === "undefined") return false;
  return /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
}

/** Fetch a URL we already serve (image proxy or download file) into memory and wrap it as a File
 *  with a real name and MIME type (the server sends application/octet-stream, which the iOS
 *  share sheet refuses). The app window never navigates to the file. */
export async function fetchAsFile(url: string, fallbackName: string): Promise<File> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`fetch_${r.status}`);
  const blob = await r.blob();
  let name = fallbackName;
  const srvType = (blob.type || "").split(";")[0].toLowerCase();
  if (!extOf(name) && EXT_BY_TYPE[srvType]) name = `${name}.${EXT_BY_TYPE[srvType]}`;
  const type = TYPE_BY_EXT[extOf(name)] || (srvType && srvType !== "application/octet-stream" ? srvType : "application/octet-stream");
  return new File([blob], name, { type });
}

/** Save a File without leaving the page: blob URL + anchor with the download attribute. */
export function downloadBlob(file: File) {
  const href = URL.createObjectURL(file);
  const a = document.createElement("a");
  a.href = href; a.download = file.name; a.rel = "noopener"; a.style.display = "none";
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(href), 60000);
}

/** Open the share sheet with the files. Returns true when the sheet handled the save
 *  (or the user dismissed it), false when this browser cannot share files and the
 *  caller should fall back to a normal download. */
export async function shareFiles(files: File[], title?: string): Promise<boolean> {
  if (!files.length || !canShareFiles(files)) return false;
  try {
    await navigator.share(title ? { files, title } : { files });
    return true;
  } catch (e) {
    // Dismissing the sheet rejects with AbortError; that is a finished save flow, not a failure.
    return (e as Error).name === "AbortError";
  }
}

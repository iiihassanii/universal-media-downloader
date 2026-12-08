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

/** Fetch a URL we already serve (image proxy or download file) and wrap it as a File
 *  with a sensible name/extension so the share sheet recognises it. */
export async function fetchAsFile(url: string, fallbackName: string): Promise<File> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`fetch_${r.status}`);
  const blob = await r.blob();
  const type = (blob.type || "application/octet-stream").split(";")[0].toLowerCase();
  let name = fallbackName;
  if (!/\.[a-z0-9]{2,5}$/i.test(name) && EXT_BY_TYPE[type]) name = `${name}.${EXT_BY_TYPE[type]}`;
  return new File([blob], name, { type });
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

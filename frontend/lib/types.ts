export interface MediaFormat { format_id: string; type: "video" | "audio"; container: string; resolution: string | null; codec?: string | null; bitrate?: number | null; filesize?: number | null; has_audio?: boolean; is_original: boolean; }
export interface MediaImage { id: string; url?: string; position: number; width?: number | null; height?: number | null; }
export interface MediaItem { id: string; platform: string; platform_name: string; title: string; description?: string; thumbnail?: string | null; duration?: number | null; type: "video" | "audio" | "image" | "gallery"; formats: MediaFormat[]; images: MediaImage[]; subtitles?: { lang: string; formats: string[] }[]; }
export interface AnalysisJob { id: string; status: string; platform?: string; media_id?: string | null; progress?: number; error_code?: string | null; }
export interface DownloadJob { id: string; status: string; progress?: number; error_code?: string | null; files?: { name: string; size: number }[]; }
export interface Platform { name: string; slug: string; domains: string[]; is_enabled: boolean; }
export type Lang = "en" | "ar";
export const STRINGS: Record<Lang, Record<string, string>> = {
  en: { tagline: "Save public media you are allowed to download — video, audio, images and galleries.", paste: "Paste a media URL", analyze: "Analyze", supported: "Supported sources", how: "How it works", faq: "FAQ", terms: "Terms", privacy: "Privacy", about: "About", invalid: "Please enter a valid http(s) URL.", unsupported: "This source is not supported yet.", selectAll: "Select all", deselectAll: "Deselect all", selected: "selected", download: "Download", individual: "Download individually — original files", zip: "Download selected images as ZIP", formats: "Available formats", original: "Original", converted: "Converted" },
  ar: { tagline: "احفظ الوسائط العامة المسموح بتنزيلها — فيديو وصوت وصور ومعارض.", paste: "الصق رابط وسائط", analyze: "تحليل", supported: "المصادر المدعومة", how: "كيف يعمل", faq: "الأسئلة الشائعة", terms: "الشروط", privacy: "الخصوصية", about: "حول", invalid: "يرجى إدخال رابط http(s) صالح.", unsupported: "هذا المصدر غير مدعوم بعد.", selectAll: "تحديد الكل", deselectAll: "إلغاء تحديد الكل", selected: "محدد", download: "تنزيل", individual: "تنزيل فردي — الملفات الأصلية", zip: "تنزيل الصور المحددة كملف ZIP", formats: "الصيغ المتاحة", original: "أصلي", converted: "محوّل" },
};
export function fmtSize(n?: number | null): string {
  if (!n) return "—";
  const u = ["B", "KB", "MB", "GB"]; let i = 0; let v = n;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(1)} ${u[i]}`;
}

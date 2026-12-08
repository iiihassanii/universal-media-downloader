"use client";
import { useApp } from "@/components/Providers";
export default function Page() {
  const { lang } = useApp();
  const T = {"en": {"title": "About", "body": ["Universal Media Downloader is a free tool: paste a link, see the real formats available for that content, and download what you are allowed to save. Analysis and downloads happen on the home page. Temporary storage only, no permanent media hosting."]}, "ar": {"title": "حول", "body": ["Universal Media Downloader أداة مجانية: الصق الرابط، شاهد الصيغ الحقيقية المتاحة لهذا المحتوى، ونزّل ما يُسمح لك بحفظه. يتم التحليل والتنزيل في الصفحة الرئيسية. تخزين مؤقت فقط بدون استضافة دائمة للوسائط."]}} as const;
  const c = T[lang];
  return <article className="space-y-4 max-w-2xl"><h1 className="text-3xl font-bold">{c.title}</h1>{c.body.map((p) => <p key={p} className="text-slate-700 dark:text-slate-300 leading-relaxed">{p}</p>)}</article>;
}

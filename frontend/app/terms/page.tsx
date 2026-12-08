"use client";
import { useApp } from "@/components/Providers";
export default function Page() {
  const { lang } = useApp();
  const T = {"en": {"title": "Terms of Service", "body": ["Use this service only for content you own, are licensed to download, or are otherwise authorized to access. Do not bypass DRM, authentication, or platform restrictions. Do not use the service to infringe copyright or violate any platform's terms. Files are temporary and deleted automatically. The service is provided as-is, with best-effort compatibility and no guarantee of availability for any particular source. Abuse, including attempts to access internal systems, may lead to blocking."]}, "ar": {"title": "شروط الخدمة", "body": ["استخدم هذه الخدمة فقط للمحتوى الذي تملكه أو المرخّص لك بتنزيله أو المسموح لك بالوصول إليه. لا تتجاوز DRM أو المصادقة أو قيود المنصات. لا تستخدم الخدمة لانتهاك حقوق النشر أو شروط أي منصة. الملفات مؤقتة وتُحذف تلقائياً. تُقدَّم الخدمة كما هي بأفضل جهد ودون ضمان توفر أي مصدر معيّن. قد يؤدي إساءة الاستخدام، ومنها محاولة الوصول إلى أنظمة داخلية، إلى الحظر."]}} as const;
  const c = T[lang];
  return <article className="space-y-4 max-w-2xl"><h1 className="text-3xl font-bold">{c.title}</h1>{c.body.map((p) => <p key={p} className="text-slate-700 dark:text-slate-300 leading-relaxed">{p}</p>)}</article>;
}

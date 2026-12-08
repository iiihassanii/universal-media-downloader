"use client";
import { useApp } from "@/components/Providers";
export default function Page() {
  const { lang } = useApp();
  const T = {"en": {"title": "Privacy Policy", "body": ["No account is required. We do not build a permanent media archive; files and job data expire (about 1 hour) and are deleted. We do not retain raw IP addresses; rate limiting uses a hashed client key. We do not log full source URLs that may contain private tokens. Recent history is stored only in your own browser (localStorage) and can be cleared from the home page."]}, "ar": {"title": "سياسة الخصوصية", "body": ["لا حاجة إلى حساب. لا نبني أرشيفاً دائماً للوسائط؛ تنتهي الملفات وبيانات المهام (بعد ساعة تقريباً) وتُحذف. لا نحتفظ بعناوين IP الخام؛ يستخدم تحديد المعدل مفتاح عميل مجزّأ. لا نسجل روابط المصدر الكاملة التي قد تحتوي رموزاً خاصة. يُحفظ السجل الأخير في متصفحك فقط ويمكن مسحه من الصفحة الرئيسية."]}} as const;
  const c = T[lang];
  return <article className="space-y-4 max-w-2xl"><h1 className="text-3xl font-bold">{c.title}</h1>{c.body.map((p) => <p key={p} className="text-slate-700 dark:text-slate-300 leading-relaxed">{p}</p>)}</article>;
}

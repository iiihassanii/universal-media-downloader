export type FormatKind = "video_audio" | "video_only" | "audio";
export interface MediaFormat { format_id: string; type: "video" | "audio"; kind?: FormatKind; container: string; resolution: string | null; codec?: string | null; bitrate?: number | null; filesize?: number | null; has_audio?: boolean; is_original: boolean; }
export interface MediaImage { id: string; position: number; width?: number | null; height?: number | null; ext?: string; }
export interface MediaItem { id: string; platform: string; platform_name: string; title: string; description?: string; thumbnail?: string | null; duration?: number | null; type: "video" | "audio" | "image" | "gallery"; formats: MediaFormat[]; images: MediaImage[]; subtitles?: { lang: string; formats: string[] }[]; }
export interface AnalysisJob { id: string; status: string; platform?: string; media_id?: string | null; progress?: number; error_code?: string | null; error_detail?: string | null; }
export interface JobFile { name: string; size?: number | null; kind?: string }
export interface DownloadJob { id: string; status: string; progress?: number; error_code?: string | null; files?: JobFile[]; }
export interface Platform { name: string; slug: string; domains: string[]; is_enabled: boolean; }
export type Lang = "en" | "ar";

export const STRINGS: Record<Lang, Record<string, string>> = {
  en: {
    navSupported: "Supported sites", navFaq: "FAQ", navAbout: "About",
    heroA: "Any link. Any format.", heroB: "Yours to keep.",
    tagline: "Paste a link. See every real format, pick one, and save it. Video, audio-only, images and whole galleries.",
    paste: "Paste a media URL", pasteBtn: "Paste", clear: "Clear", analyze: "Analyze", analyzing: "Analyzing…",
    legalLine: "No account. No permanent storage. Only content you own or are allowed to download. No DRM or login bypass.",
    invalid: "Please enter a valid http(s) link.",
    supported: "Supported sources", supportedNote: "Best-effort support through yt-dlp. Availability varies by platform and is not guaranteed.",
    how: "How it works", how1: "Paste or share a link", how2: "We analyze the source, right here", how3: "Pick video, audio only or images", how4: "Download before it expires",
    faq: "FAQ", terms: "Terms", privacy: "Privacy", about: "About",
    faqFreeQ: "Is it free? Do I need an account?", faqFreeA: "Free at launch, no account required.",
    faqKeepQ: "How long are files kept?", faqKeepA: "Temporary only. Jobs and files expire after about 1 hour and are deleted automatically.",
    faqNoAudioQ: "What does \"No audio\" mean?", faqNoAudioA: "Some sites publish the picture and the sound as separate files. A format marked \"No audio\" is the picture only. Choose \"Video + audio\" to get a normal video with sound.",
    footerTemp: "Temporary files only. Downloads expire automatically.",
    step_queued: "Queued", step_running: "Analyzing", step_preparing: "Preparing", step_downloading: "Downloading", step_processing: "Processing", step_completed: "Done",
    slowStart: "The server is waking up or busy. Still waiting…", elapsed: "{n}s",
    tabVideoAudio: "Video + audio", tabAudio: "Audio only", tabVideoOnly: "Video only",
    noAudio: "No audio", noAudioNote: "These files contain the picture only, with no sound. Use \"Video + audio\" for a normal video.",
    quality: "Quality / format", converted: "converted", original: "original", best: "Best",
    mp3: "MP3 audio", audioBest: "Audio (best available)", audioOrig: "Audio",
    download: "Download", downloadAgain: "Save again", saveFile: "Save file", preparing: "Preparing your file…", ready: "Ready. Your download should start; if not, tap Save file.",
    retry: "Try again", noFormats: "No formats were reported for this source.", subtitles: "Subtitles",
    minutes: "min",
    galleryTitle: "Images", imagesCount: "{n} images", selectAll: "Select all", deselectAll: "Deselect all", selectedOf: "{a} of {b} selected",
    downloadAll: "Download all (ZIP)", downloadSelected: "Download selected ({n})", asZip: "Pack the selected images as one ZIP",
    saveImage: "Save image", preview: "Preview", close: "Close", imageN: "Image {n}", zipReady: "ZIP is ready.",
    saveToPhotos: "Save to Photos", preparingShare: "Preparing…",
    shareHint: "This opens the iPhone share sheet. Choose \"Save Image\" / \"Save Video\" for Photos, or \"Save to Files\".",
    savingMany: "Saving {n} images one by one. If your browser asks, allow multiple downloads.",
    mixedNote: "This post also contains video. It is listed below.",
    imageOne: "1 image", saveToDevice: "Save to Photos / Files", saveNToDevice: "Save {n} files to Photos / Files", readyIos: "Ready. Tap the button to save it.",
    showPreview: "Show preview", pressHold: "Press and hold the item below, then choose Save to Photos or Save to Files.",
    shareFailed: "The share sheet could not open. Use the preview below and press and hold to save.",
    shareCancelled: "Save cancelled. Nothing was saved - tap the button again when you are ready.",
    shareFailedTech: "Reason: {reason}",
    notIos: "may not play on iPhone",
    err_tiktok_photo_blocked: "TikTok did not show this photo post to our server (it served a bot check instead). We do not bypass that. Try again later, or save it from the TikTok app.",
    err_tiktok_photo_unavailable: "We could not read the slides of this TikTok photo post. It may be private, removed, or TikTok changed its page.",
    err_invalid_url: "That does not look like a valid link.", err_unsupported_source: "This site is not supported yet.", err_ssrf_blocked: "That address is not allowed.", err_unresolvable_host: "We could not find that website.",
    err_rate_limited: "Too many requests. Wait a minute and try again.", err_too_many_concurrent: "Too many downloads running at once. Try again in a moment.",
    err_instagram_login_required: "Instagram only shows this post to logged-in users, or is blocking our server. We do not bypass logins. Try a different public post, or download it from the Instagram app.",
    err_private_or_restricted: "This content is private, age-restricted or needs a login. We cannot download it.",
    err_source_blocked_bot_check: "The site blocked our server with a bot check. Try again later or try another link.",
    err_source_unavailable: "This content is unavailable or was removed.", err_drm_protected: "This content is DRM-protected. We cannot download it.",
    err_no_downloadable_media: "The site answered, but exposed nothing we can download.", err_extraction_failed: "Could not analyze this link. It may be private, removed or unsupported.",
    err_analysis_timeout: "Analysis took too long. Try again.", err_extractor_unavailable: "The download engine is not available on the server.",
    err_download_failed: "The download failed. Try another format.", err_format_not_available: "That format is no longer available. Analyze the link again.",
    err_download_timeout: "The download took too long and was stopped.", err_output_too_large: "The file is too large for this service.",
    err_image_fetch_failed: "Could not fetch an image from the source.", err_processing_failed: "Something went wrong while preparing the file.",
    err_media_not_found: "This analysis expired. Analyze the link again.", err_job_not_found: "The server restarted and lost this job. Analyze the link again.",
    err_network: "Cannot reach the server. Check your connection and try again.", err_timeout: "This is taking too long. Try again.", err_unknown: "Something went wrong.",
  },
  ar: {
    navSupported: "المواقع المدعومة", navFaq: "الأسئلة الشائعة", navAbout: "حول",
    heroA: "أي رابط. أي صيغة.", heroB: "تبقى ملكك.",
    tagline: "الصق الرابط، شاهد كل الصيغ المتاحة فعلاً، اختر واحدة واحفظها. فيديو أو صوت فقط أو صور ومعارض كاملة.",
    paste: "الصق رابط الوسائط", pasteBtn: "لصق", clear: "مسح", analyze: "تحليل", analyzing: "جارٍ التحليل…",
    legalLine: "بدون حساب. بدون تخزين دائم. فقط المحتوى الذي تملكه أو يُسمح لك بتنزيله. بدون تجاوز DRM أو تسجيل الدخول.",
    invalid: "يرجى إدخال رابط http(s) صالح.",
    supported: "المصادر المدعومة", supportedNote: "دعم بأفضل جهد عبر yt-dlp. التوفر يختلف حسب المنصة وغير مضمون.",
    how: "كيف يعمل", how1: "الصق الرابط أو شاركه", how2: "نحلل المصدر هنا في نفس الصفحة", how3: "اختر فيديو أو صوت فقط أو صور", how4: "نزّل قبل انتهاء الصلاحية",
    faq: "الأسئلة الشائعة", terms: "الشروط", privacy: "الخصوصية", about: "حول",
    faqFreeQ: "هل هو مجاني؟ هل أحتاج حساباً؟", faqFreeA: "مجاني عند الإطلاق ولا يحتاج حساباً.",
    faqKeepQ: "كم تُحفظ الملفات؟", faqKeepA: "مؤقتاً فقط. تنتهي المهام والملفات بعد ساعة تقريباً وتُحذف تلقائياً.",
    faqNoAudioQ: "ماذا تعني \"بدون صوت\"؟", faqNoAudioA: "بعض المواقع تنشر الصورة والصوت كملفين منفصلين. الصيغة المكتوب عليها \"بدون صوت\" هي الصورة فقط. اختر \"فيديو + صوت\" للحصول على فيديو عادي بصوته.",
    footerTemp: "ملفات مؤقتة فقط. تنتهي التنزيلات تلقائياً.",
    step_queued: "في الانتظار", step_running: "جارٍ التحليل", step_preparing: "تجهيز", step_downloading: "تنزيل", step_processing: "معالجة", step_completed: "تم",
    slowStart: "الخادم يستيقظ أو مشغول. ما زلنا ننتظر…", elapsed: "{n} ث",
    tabVideoAudio: "فيديو + صوت", tabAudio: "صوت فقط", tabVideoOnly: "فيديو فقط",
    noAudio: "بدون صوت", noAudioNote: "هذه الملفات تحتوي على الصورة فقط بدون صوت. استخدم \"فيديو + صوت\" للحصول على فيديو عادي.",
    quality: "الجودة / الصيغة", converted: "محوّل", original: "أصلي", best: "الأفضل",
    mp3: "صوت MP3", audioBest: "صوت (أفضل جودة متاحة)", audioOrig: "صوت",
    download: "تنزيل", downloadAgain: "حفظ مرة أخرى", saveFile: "حفظ الملف", preparing: "جارٍ تجهيز ملفك…", ready: "جاهز. يفترض أن يبدأ التنزيل، وإن لم يبدأ اضغط حفظ الملف.",
    retry: "حاول مرة أخرى", noFormats: "لم يتم الإبلاغ عن أي صيغ لهذا المصدر.", subtitles: "الترجمات",
    minutes: "د",
    galleryTitle: "الصور", imagesCount: "{n} صور", selectAll: "تحديد الكل", deselectAll: "إلغاء تحديد الكل", selectedOf: "{a} من {b} محددة",
    downloadAll: "تنزيل الكل (ZIP)", downloadSelected: "تنزيل المحدد ({n})", asZip: "ضم الصور المحددة في ملف ZIP واحد",
    saveImage: "حفظ الصورة", preview: "معاينة", close: "إغلاق", imageN: "صورة {n}", zipReady: "ملف ZIP جاهز.",
    saveToPhotos: "حفظ في الصور", preparingShare: "جارٍ التجهيز…",
    shareHint: "تفتح ورقة المشاركة في iPhone. اختر \"حفظ الصورة\" / \"حفظ الفيديو\" للصور، أو \"حفظ في الملفات\".",
    savingMany: "جارٍ حفظ {n} صور واحدة تلو الأخرى. إذا سأل المتصفح فاسمح بالتنزيلات المتعددة.",
    mixedNote: "يحتوي هذا المنشور أيضاً على فيديو. هو مدرج أدناه.",
    imageOne: "صورة واحدة", saveToDevice: "حفظ في الصور / الملفات", saveNToDevice: "حفظ {n} ملفات في الصور / الملفات", readyIos: "جاهز. اضغط الزر لحفظه.",
    showPreview: "عرض المعاينة", pressHold: "اضغط مطولاً على العنصر أدناه ثم اختر حفظ في الصور أو حفظ في الملفات.",
    shareFailed: "تعذّر فتح ورقة المشاركة. استخدم المعاينة أدناه واضغط مطولاً للحفظ.",
    shareCancelled: "أُلغي الحفظ. لم يُحفظ شيء - اضغط الزر مجدداً عندما تكون جاهزاً.",
    shareFailedTech: "السبب: {reason}",
    notIos: "قد لا يعمل على iPhone",
    err_tiktok_photo_blocked: "لم يعرض تيك توك هذا المنشور المصوّر لخادمنا (أظهر فحص روبوتات بدلاً من ذلك). نحن لا نتجاوز ذلك. حاول لاحقاً أو احفظه من تطبيق تيك توك.",
    err_tiktok_photo_unavailable: "تعذّر قراءة صور هذا المنشور في تيك توك. قد يكون خاصاً أو محذوفاً أو أن تيك توك غيّر صفحته.",
    err_invalid_url: "هذا لا يبدو رابطاً صالحاً.", err_unsupported_source: "هذا الموقع غير مدعوم بعد.", err_ssrf_blocked: "هذا العنوان غير مسموح.", err_unresolvable_host: "تعذر العثور على هذا الموقع.",
    err_rate_limited: "طلبات كثيرة. انتظر دقيقة ثم حاول مجدداً.", err_too_many_concurrent: "تنزيلات كثيرة تعمل معاً. حاول بعد قليل.",
    err_instagram_login_required: "إنستغرام يعرض هذا المنشور للمسجّلين فقط أو يحظر خادمنا. نحن لا نتجاوز تسجيل الدخول. جرّب منشوراً عاماً آخر أو نزّله من تطبيق إنستغرام.",
    err_private_or_restricted: "هذا المحتوى خاص أو مقيّد بالعمر أو يحتاج تسجيل دخول. لا يمكننا تنزيله.",
    err_source_blocked_bot_check: "حظر الموقع خادمنا بفحص الروبوتات. حاول لاحقاً أو جرّب رابطاً آخر.",
    err_source_unavailable: "هذا المحتوى غير متاح أو تمت إزالته.", err_drm_protected: "هذا المحتوى محمي بـ DRM. لا يمكننا تنزيله.",
    err_no_downloadable_media: "ردّ الموقع لكنه لم يعرض أي شيء يمكن تنزيله.", err_extraction_failed: "تعذر تحليل هذا الرابط. قد يكون خاصاً أو محذوفاً أو غير مدعوم.",
    err_analysis_timeout: "استغرق التحليل وقتاً طويلاً. حاول مجدداً.", err_extractor_unavailable: "محرك التنزيل غير متوفر على الخادم.",
    err_download_failed: "فشل التنزيل. جرّب صيغة أخرى.", err_format_not_available: "هذه الصيغة لم تعد متاحة. حلّل الرابط مرة أخرى.",
    err_download_timeout: "استغرق التنزيل وقتاً طويلاً وتم إيقافه.", err_output_too_large: "الملف كبير جداً لهذه الخدمة.",
    err_image_fetch_failed: "تعذر جلب صورة من المصدر.", err_processing_failed: "حدث خطأ أثناء تجهيز الملف.",
    err_media_not_found: "انتهت صلاحية هذا التحليل. حلّل الرابط مرة أخرى.", err_job_not_found: "أُعيد تشغيل الخادم وفُقدت هذه المهمة. حلّل الرابط مرة أخرى.",
    err_network: "تعذر الوصول إلى الخادم. تحقق من اتصالك وحاول مجدداً.", err_timeout: "يستغرق هذا وقتاً طويلاً. حاول مجدداً.", err_unknown: "حدث خطأ ما.",
  },
};
export function fmtSize(n?: number | null): string {
  if (!n) return "";
  const u = ["B", "KB", "MB", "GB"]; let i = 0; let v = n;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(i === 0 ? 0 : 1)} ${u[i]}`;
}
export function fmtDuration(s?: number | null): string {
  if (!s) return "";
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = Math.floor(s % 60);
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}` : `${m}:${String(sec).padStart(2, "0")}`;
}

# Backend fix report
1. extractor.py: yt-dlp exits 101 with --max-downloads 1 even on success; code treated it as failure -> every analyze returned extraction_failed. Now 0/101 with JSON = success.
2. extractor.py: the generic-extractor fallback overwrote the real error with "Unsupported URL". Real error is now kept; bot check is classified as source_blocked_bot_check.
3. main.py: optional CORS_ORIGIN_REGEX env (e.g. for Vercel preview URLs); blank CORS entries ignored.
Env (Railway): CORS_ORIGINS must contain the exact frontend origin (no trailing slash). Vercel: API_URL (build time) = Railway https URL, keep NEXT_PUBLIC_API_URL=/api/v1, or set NEXT_PUBLIC_API_URL to the Railway URL + /api/v1 and use CORS.

## Round 2: inline analysis, galleries, Instagram images, UI
Causes
- Instagram image posts: yt-dlp never lists pictures as formats. Image slides arrive as `thumbnails`, and image-only posts raise "There is no video in this post". The old code treated thumbnails as "not a gallery", always returned `images: []`, and the gallery download was a stub that always failed. Carousels were also cut to the first slide (`--max-downloads 1` with per-line JSON).
- Login-gated Instagram posts returned a vague error. They now return `instagram_login_required` with a clear message in English and Arabic. Nothing bypasses logins.
- "Queued" on /processing: the live API and the Vercel proxy both complete analysis in about 5 s (tested), so the backend was not stuck. The old page swallowed polling errors and showed "queued" until a 120 s timeout. Polling now retries, shows elapsed time and real errors.
Changes: see README sections below / git diff. New backend env vars (all optional): ANALYSIS_CONCURRENCY (2), RATE_ANALYZE_PER_MIN (10), RATE_DOWNLOAD_PER_MIN (8), MAX_CONCURRENT_DOWNLOADS (3), YTDLP_COOKIES_B64 or YTDLP_COOKIES_FILE (your OWN logged-in session cookies, only if you choose; use a throwaway account, it can get that account limited).

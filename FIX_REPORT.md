# Backend fix report
1. extractor.py: yt-dlp exits 101 with --max-downloads 1 even on success; code treated it as failure -> every analyze returned extraction_failed. Now 0/101 with JSON = success.
2. extractor.py: the generic-extractor fallback overwrote the real error with "Unsupported URL". Real error is now kept; bot check is classified as source_blocked_bot_check.
3. main.py: optional CORS_ORIGIN_REGEX env (e.g. for Vercel preview URLs); blank CORS entries ignored.
Env (Railway): CORS_ORIGINS must contain the exact frontend origin (no trailing slash). Vercel: API_URL (build time) = Railway https URL, keep NEXT_PUBLIC_API_URL=/api/v1, or set NEXT_PUBLIC_API_URL to the Railway URL + /api/v1 and use CORS.

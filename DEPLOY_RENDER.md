# Deploy on Render (free tier) — for a few users, mostly reels

## Is free enough? Yes, for this usage.

- **Users:** few → the 750 free instance-hours/month cover both services,
  and the 15-minute sleep / ~1-minute wake-up is only felt on the first
  request after idle time.
- **Reels:** short videos → small files, 512 MB RAM is enough, and the
  app's own 500 MB cap is the real limit, not Render.
- **Storage:** no persistent disk on free, but this app deletes temp
  files anyway by design.

## Honest warning about reels

Instagram reels are the hardest source. Many need login or are blocked
by Instagram, so some reels will still fail with `extraction_failed`
even with the backend live. YouTube and direct MP4/MP3 links work best.
Never promise a reel will download — the API fails honestly instead.

## Steps (about 10 minutes, $0)

1. **Push the code to GitHub.** Create a repo, upload the contents of
   `universal-media-downloader/` (including `render.yaml` at the root).
2. **Render account:** sign up at render.com (free, GitHub login works).
3. **New → Blueprint** → connect the GitHub repo → Render reads
   `render.yaml` and shows two free services: `umd-api` and `umd-web`.
4. Click **Apply**. First deploy takes a few minutes (Docker build for
   the API installs FFmpeg + yt-dlp).
5. **Wake the API first:** open `https://umd-api.onrender.com/api/v1/health`
   — wait ~1 min on first load, expect `{"status":"ok"}`.
6. **Open the app:** `https://umd-web.onrender.com` — paste a link and test.
   If the web service was deployed before the API woke up, just reload.

## If something fails

- `umd-api` build fails → check the Deploy Logs in Render; the usual
  cause is a yt-dlp / pip version pin. The pins in
  `backend/requirements.txt` were verified locally on 2026-12-08.
- Analysis returns `extraction_failed` on a reel → that source is
  blocking extraction (often login-only). Try a public YouTube link to
  confirm the backend itself works.
- First request is slow → normal on free tier (sleep/wake), not an error.

## When to pay

Upgrade the API to Starter ($7/mo) only if: users complain about the
1-minute wake-up, you need it always-on, or reels regularly exceed
512 MB during FFmpeg merging. Do not add paid Postgres yet — the
backend currently uses an in-memory job store.

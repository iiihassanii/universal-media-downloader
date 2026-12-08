# Deploy on Railway (free plan) — the recommended route

## Why Railway fits this project

- **Free plan:** $0/month, $5 of usage credit every month, no credit
  card. New accounts also get a 30-day trial with a one-time $5 grant.
- **Sleep when idle:** services sleep after 5–10 minutes without
  outbound traffic and wake on the next request — perfect for a few
  users, because you only pay (from the $5 credit) while a service is
  awake.
- **Docker native:** Railway builds the Dockerfiles already in this
  repo, so FFmpeg + yt-dlp come along for free. No extra setup.
- **Per-service limits on Free:** 1 vCPU / 0.5 GB RAM each — enough
  for short reels.

## Watch-outs (honest)

- The $5 credit is shared across **both** services (API + web). With
  few users who trigger short wake-ups, it usually lasts the month;
  if it runs out, services stop until the next cycle.
- **Cheaper combo if credit runs short:** keep the API on Railway and
  host the Next.js frontend on Vercel Hobby (free). The frontend
  already proxies `/api/*` to `API_URL`, so just set that variable
  in Vercel to the Railway API URL.
- Instagram reels are still the hardest source — some need login or
  are blocked, and will fail honestly with `extraction_failed` even
  when the backend is live. YouTube / direct MP4 / MP3 work best.

## Steps (about 10 minutes, $0)

1. **Push the code to GitHub** — the whole
   `universal-media-downloader/` folder, including `backend/`,
   `frontend/`, and their `railway.json` files.
2. **Railway account:** sign up at railway.com (free, GitHub login).
3. **New Project → Deploy from GitHub repo** → pick the repo.
4. **Create the API service:**
   - Add a service from the same repo, set **Root Directory** to
     `backend`, Railway detects the Dockerfile automatically.
   - Variables: `STORAGE_DIR=/tmp/umd-storage`
     and `CORS_ORIGINS=https://<your-web-domain>` (set after step 5,
     or `*` for a quick trial only).
   - Generate a domain for it (Settings → Networking → Generate
     Domain). Note the URL, e.g. `https://umd-api.up.railway.app`.
   - Wait for deploy, then open
     `https://umd-api.up.railway.app/api/v1/health` — expect
     `{"status":"ok"}` (first load may take ~1 min if it slept).
5. **Create the web service:**
   - Add another service from the same repo, **Root Directory** to
     `frontend`.
   - Variables: `API_URL=https://umd-api.up.railway.app`
     and `NEXT_PUBLIC_API_URL=/api/v1`, `NODE_ENV=production`.
   - Generate a domain for it, open it, paste a link and test.
6. **Update CORS:** go back to the API service and set
   `CORS_ORIGINS` to the exact web domain from step 5, then redeploy
   the API (Railway redeploys on variable change).

## If something fails

- Build fails → check Deploy Logs; the Dockerfile pins were verified
  locally on 2026-12-08 (`backend/requirements.txt`).
- `extraction_failed` on a reel → source is blocking extraction
  (often login-only). Test a public YouTube link to confirm the
  backend itself works.
- Services stopped mid-month → the $5 credit ran out. Wait for the
  next cycle, or move the frontend to Vercel free (see above) so
  Railway credit goes to the API only.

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
- **Cheaper combo if credit runs short (recommended):** keep the API
  on Railway and host the Next.js frontend on Vercel Hobby (free).
  The frontend already proxies `/api/*` to `API_URL`, so just set
  that variable in Vercel to the Railway API URL. See "Frontend on
  Vercel" below — this is the setup the user chose.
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

## Frontend on Vercel (instead of a second Railway service)

This saves the whole Railway $5 credit for the API alone.

1. **Vercel account:** sign up at vercel.com (free Hobby, GitHub login).
2. **Add New → Project** → Import the same GitHub repo.
3. **Configure the project:**
   - Framework Preset: **Next.js** (auto-detected).
   - **Root Directory:** `frontend`
     (or `universal-media-downloader/frontend` if you uploaded the
     folder itself — same rule as Railway: it must point at the
     folder containing `package.json`).
   - Build Command / Output: leave the defaults (`npm run build`).
4. **Environment Variables** (before Deploy):
   - `API_URL` = the Railway API domain, e.g.
     `https://umd-api.up.railway.app`
   - `NEXT_PUBLIC_API_URL` = `/api/v1`
   - `NODE_ENV` = `production`
5. Click **Deploy**. Vercel gives you a `https://<project>.vercel.app`
   URL. Open it and test a link.
6. **Update CORS on Railway:** in the API service set
   `CORS_ORIGINS=https://<project>.vercel.app` (exact Vercel
   domain, no trailing slash) and redeploy the API. Without this,
   the browser may block API calls from the Vercel origin.

## If something fails

- **`npm: not found` / `exit code: 127` in the web build** → the
  service's Root Directory is wrong. Railway is building from the
  repo root, where there is no `package.json`, so its builder uses
  an image with no Node. Fix (30 seconds, no code change):
  1. In Railway, open the **web** service → **Settings** →
     **Source** → **Root Directory** and set it to `frontend`
     (if your repo root *is* the unzipped folder; if you uploaded
     the folder itself, set it to `universal-media-downloader/frontend`).
  2. In the same service → **Settings** → **Build** → **Builder**
     → choose **Dockerfile** (not Railpack), Dockerfile Path
     `Dockerfile`. The `railway.json` next to it already says this.
  3. **Redeploy**. The build must now start with
     `FROM node:20-alpine`, not with `railpack-plan.json`.
  4. Same rule for the API service: Root Directory `backend`
     (or `universal-media-downloader/backend`), Builder **Dockerfile**.
  The `npm start -- -p $PORT` line in the log is fine — it is the
  start command from the Dockerfile; the failure is only that the
  build step ran without Node because of the wrong root.
- Build fails → check Deploy Logs; the Dockerfile pins were verified
  locally on 2026-12-08 (`backend/requirements.txt`).
- `extraction_failed` on a reel → source is blocking extraction
  (often login-only). Test a public YouTube link to confirm the
  backend itself works.
- Services stopped mid-month → the $5 credit ran out. Wait for the
  next cycle, or move the frontend to Vercel free (see above) so
  Railway credit goes to the API only.

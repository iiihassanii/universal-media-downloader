# Build Report — Universal Media Downloader

Built 2026-12-08 from `workspace/user/files/Universal_Media_Downloader_Project_Spec.md`. Monorepo root: `~/workspace/universal-media-downloader/`.

## What was built

- **Backend** (`backend/`): FastAPI app — `app/main.py`, `app/api.py` (all 11 spec §5.5 endpoints), `app/security.py` (SSRF: http/https only, localhost/private/loopback/link-local/multicast/CGNAT rejected, DNS resolve + validate every address, redirect revalidation helper, metadata IPs blocked, platform detection), `app/extractor.py` (yt-dlp via subprocess arg array, never shell, 45 s timeout, normalization, graceful failure with safe error codes), `app/jobs.py` (in-memory store, atomic state machines per §5.4), `app/rate_limit.py` (5/min analyze, 3/min download, 2 concurrent, 500 MB max, hashed client keys), `app/storage.py` (per-job temp dirs, cleanup, ZIP_STORED ZIP preserving original bytes + filename-collision suffixes), `worker.py` (RQ/cleanup entrypoint), `db/migrations/001_init.sql` (exact spec §6.3 SQL + check constraints for statuses/delivery modes/media types/progress + platform seed), `requirements.txt`, `Dockerfile` (non-root, ffmpeg).
- **Frontend** (`frontend/`): Next.js 14 + TypeScript + Tailwind. Routes: `/`, `/download/[id]`, `/processing/[id]`, `/share`, `/supported-sites`, `/faq`, `/terms`, `/privacy`, `/about`. Components: UrlInput, AnalysisResult, FormatSelector, GallerySelector (grid, checkbox toggle, Select All/Deselect All, "X of Y selected", lightbox, download disabled at 0 selected, delivery radio individual-default vs ZIP), ProgressTracker, ThemeToggle, LanguageToggle (EN/AR full RTL via `dir`, persisted in localStorage), PWA manifest with share_target (`/share`, GET, title/text/url), service-worker registration, real 192/512 PNG icons, `lib/api.ts` + `lib/types.ts`.
- **Demo** (`demo/index.html`, single file + `demo/README.md`): mirrors the real design; EN/AR RTL, dark/light, platform detection, 8-image gallery (picsum.photos) with real JSZip ZIP generation, video formats with Original/Converted labels and a real incremental progress bar, `?url=`/`?text=` prefill, localStorage history, supported-sites grid, FAQ accordion.
- **Root**: `README.md`, `docker-compose.yml` (web, api, postgres, redis, worker, cleanup), `.env.example`, `.gitignore`.

## Verification (commands + results)

| Check | Command | Result |
|---|---|---|
| Backend compile | `python -m py_compile app/*.py worker.py` | OK |
| Backend tests | `.venv/bin/python -m pytest tests/ -q` | **11 passed** (URL validation, SSRF rejection, state transitions, gallery ownership validation, ZIP byte preservation + collision handling) |
| Backend live | `uvicorn app.main:app --port 8000`, `curl /api/v1/health` | `{"status":"ok"}`; `/platforms` returned 10 platforms; `POST /analyze` (YouTube URL) returned 202 with job id |
| Real extraction attempt | yt-dlp 2026.12.06 installed in venv; analyze of a YouTube URL | Job failed honestly with `extraction_failed` — YouTube is unreachable from this sandbox (see Limitations). Extractor fallback `python -m yt_dlp` works when the binary is not on PATH. |
| Frontend install + build | `npm install` (107 packages), `npm run build` | **Build passed** — 10 routes, no TS errors |
| Demo JS | extract inline `<script>` → `node --check` | **OK, no syntax errors** |
| Compose validity | `python -c yaml.safe_load('docker-compose.yml')` | Valid YAML, 6 services |

## Honest limitations

1. **No public trial link was produced by this build.** Docker is not installed in this sandbox and no hosting/deploy step was run, so the app was verified locally only. The trial link the user asked for needs a deploy/hosting step by the parent agent (e.g. upload `demo/index.html` via the file-hosting flow, or deploy the compose stack to a VPS). The demo file is ready at `demo/index.html`.
2. **Real downloads are best-effort.** A YouTube analysis from this sandbox fails with `extraction_failed` (network/bot-check blocked); the API never fakes success. Instagram/TikTok/Facebook etc. were not live-tested here and typically require login or block yt-dlp — documented in README and on `/supported-sites`.
3. **Gallery download in the real backend** fails honestly with `images_not_downloadable` when the extractor reports no downloadable image assets (yt-dlp does not generally expose original gallery images). Video/audio download via yt-dlp is implemented in the worker path.
4. **Job store is in-memory** in this build; PostgreSQL schema is provided but DB wiring (psycopg + RQ queue) is the next step before production. `/ready` reports this honestly.
5. **Docker Compose was not run** (no Docker in sandbox); the file is syntactically valid YAML with healthchecks, but `docker compose up` is unverified.
6. **Next.js 14.2.18** install warns of a known security vulnerability (see npm output); upgrade to a patched 14.x before production.
7. Demo uses simulated data and picsum.photos images (needs internet for images/JSZip CDN); its video download button downloads a clearly-labelled demo sample text file, not real media.

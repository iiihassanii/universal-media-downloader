# Universal Media Downloader

Public, free, no-account web app: paste or share a media URL, see the **real** formats available for that content, and download video, audio, images or galleries. Temporary storage only — no permanent media hosting, no DRM/auth bypass.

## Quick start (local dev)

```bash
cp .env.example .env
docker compose up --build        # web :3000, api :8000, postgres, redis, worker, cleanup
# Without Docker:
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --port 8000
cd frontend && npm install && npm run build && npm start   # :3000
```

Demo (no backend needed): open `demo/index.html` in a browser — simulated analysis, real gallery/ZIP behaviour via JSZip.

## Architecture

```
Browser / PWA ──> Next.js frontend ──> FastAPI API ──┬── PostgreSQL (job/media metadata)
                                                    └── Redis/RQ workers ──> yt-dlp + FFmpeg ──> temp storage
```

## API (base `/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/analyze` | Submit URL for analysis (202, job id) |
| GET | `/jobs/{id}` | Job state |
| GET | `/media/{id}` | Sanitized media details |
| GET | `/media/{id}/formats` | Available formats |
| POST | `/downloads` | Create download job (video/audio, or images with `selected_image_ids` + `delivery_mode` individual/zip) |
| GET | `/downloads/{id}` | Download state |
| GET | `/downloads/{id}/file` | Completed file |
| DELETE | `/downloads/{id}` | Cancel/remove eligible job |
| GET | `/platforms` | Supported-source info |
| GET | `/health` · `/ready` | Liveness / readiness |

Gallery: individual downloads are the default; ZIP is an explicit choice, contains only selected images, preserves original bytes (ZIP_STORED, no recompression), and dedupes filenames with stable suffixes. The backend validates every `selected_image_id` belongs to the media item.

## Security

- SSRF: http/https only; localhost/private/loopback/link-local/multicast/CGNAT rejected; DNS resolved and every address validated; redirects revalidated; metadata endpoints blocked.
- yt-dlp invoked via subprocess arg array, never shell; 45 s analysis timeout; 5 min download timeout; 500 MB max output.
- Rate limits: 5/min analyze, 3/min download, 2 concurrent jobs per client (hashed client key, no raw IPs stored).
- State machines enforced atomically (analysis: queued→running→completed/failed/expired; download: queued→preparing→downloading→processing→completed/failed/cancelled/expired).

## Honest platform notes

Platform compatibility is **best-effort via yt-dlp**, not guaranteed. Platforms change pages and protections frequently; private, login-only, deleted, DRM-protected or geo-restricted content cannot be downloaded, and the API returns a safe error code (`private_or_restricted`, `unsupported_source`, `source_unavailable`, `extraction_failed`) instead of faking success. Gallery image download requires the extractor to report downloadable image assets; if none are reported the download job fails honestly with `images_not_downloadable` rather than inventing files. In this build the job store is in-memory (PostgreSQL schema is provided in `backend/db/migrations/001_init.sql`; wiring the DB is the next step before production) and Redis/RQ is used only via the compose worker service.

## Tests

```bash
cd backend && .venv/bin/python -m pytest tests/ -q   # 11 tests
cd frontend && npm run build
node --check on the demo's extracted JS (see BUILD_REPORT.md)
```

See [BUILD_REPORT.md](BUILD_REPORT.md) for verification results and limitations.

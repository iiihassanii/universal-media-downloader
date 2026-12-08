# Fix report v5 — iPhone save-to-Photos, Photos ordering, history removal

Tested against the live Railway API and locally end-to-end (uvicorn + `next start`, driven
with an iPhone 13 browser profile). iPhone screenshots are in the delivery message.

## Root causes found

1. **Unplayable MP4 (black preview, crossed-out play icon).** The merged "Video + audio"
   selector was `bv*[height<=H]+ba/b[height<=H]/b` with `-S ext:mp4:m4a`: it sorts by
   container, not codec. Verified live: "Me at the zoo" 240p came back from the production
   API as **AV1 video inside MP4**. iOS cannot decode AV1/VP9/Opus, so the in-page preview
   cannot play and Photos refuses the file. At heights where YouTube only has VP9
   (1440p/2160p) every merged download was unplayable on iPhone.
2. **Saved videos sink into old dates in Photos.** iOS Photos sorts by the file's embedded
   creation date, and direct/original downloads kept the source file's old `creation_time`,
   so a video saved today appeared under its original upload date. Merged files had no stamp
   at all.
3. **Share sheet reliability.** `navigator.share` had no re-entry guard (a second call while
   a sheet is open rejects on iOS), a user dismissing the sheet was indistinguishable from a
   failure in diagnostics, and the real error name was swallowed, making the v4 failure
   ("The share sheet could not open") undebuggable.

## Changes

### Backend
- `app/extractor.py`: merged "Video + audio" selector now tries H.264 (`avc1`/`h264`) +
  AAC (`mp4a`/`aac`) combinations first, falling back to best-any only when the source has
  no iOS-playable stream at that height. Each merged format reports an honest `codec` hint:
  `h264` when an iPhone-ready stream exists there, otherwise the codec a merge would really
  deliver (e.g. `av01...`), which the frontend uses to warn.
- `app/postprocess.py` (new): every finished file is finalized before delivery.
  - MP4/M4V/MOV/M4A: ffprobe the streams; if the video track is not iOS-playable (VP9/AV1/…)
    and the file is under 400 MB, it is **converted** to H.264/AAC; if only the audio is
    unplayable (Opus), just the audio is converted; otherwise the file is remuxed with
    `-c copy` (lossless). All paths add `-movflags +faststart` and stamp
    `creation_time = now` (UTC), replacing any old stamp, so Photos files the item as newest.
    Transcode over 400 MB or any ffmpeg failure keeps the original file.
  - MP3: current year written to the date tag (stream copied).
  - JPEG/WebP images (gallery downloads): EXIF `DateTimeOriginal`/`DateTimeDigitized` set to
    now via piexif, pixels never recompressed. PNG/GIF carry no date field Photos reads;
    left untouched (Photos files those by save date).
- `app/api.py`: the finalizer runs on video/audio downloads, the TikTok slideshow-audio path,
  and gallery images (before zipping).
- `requirements.txt`: added `piexif==1.1.3`.
- `tests/test_postprocess.py` (new): remux keeps H.264 and replaces an old `creation_time`;
  VP9-in-MP4 is transcoded to H.264; JPEG gets EXIF dates. `tests/test_extractor.py`: asserts
  the selector prefers avc1+mp4a and the codec hint is honest. `tests/test_api.py`: the
  unsupported-source test now uses `example.com` (the old `unknown-site-xyz.example` was
  DNS-dependent and failed on machines that NXDOMAIN it — pre-existing v4 failure, unrelated
  to this fix).

### Frontend
- `components/SaveBar.tsx`: the tap handler is guarded against re-entry, keeps
  `navigator.share` synchronous with the tap (user activation preserved — the File is already
  fully in memory before the bar appears), treats `AbortError` as "Save cancelled" (not a
  failure), and on a real failure shows the actual error name (e.g. `NotAllowedError`) next to
  the fallback preview so the next failure is diagnosable from a screenshot.
- `components/FormatPicker.tsx`: on iPhone, original formats iOS cannot play (WebM/MKV,
  VP9/AV1/Opus) are marked "⚠ may not play on iPhone"; merged formats that will be converted
  server-side are marked "⚙ converted".
- **History feature removed completely**: home-page "Recent links" chips and "Clear history"
  control, the `umd-history` localStorage write in `Analyzer.tsx` (and the now-unused
  `onHistory` prop and `umd-fill` event), the `recent`/`clearHistory` strings (EN+AR), and the
  privacy-policy sentence about local history. The home page deletes any previously stored
  `umd-history` key once on load, so old entries disappear from existing devices.

## Verified

- Live production API (v4) reproduced the bug: 240p merged MP4 = AV1 video (`ffprobe`).
- Local v5 end-to-end (uvicorn + Next + iPhone 13 profile): analyze → pick format →
  Download → SaveBar → preview plays. Output file: H.264/AAC, `moov` before `mdat`
  (faststart), `creation_time` = today.
- Local yt-dlp with the new selector picks `137+140` (H.264 + AAC) for a 4K YouTube video
  instead of VP9/AV1.
- `npm run build` passes; backend test suite 26/26 passes.

## Deploy

Both sides need redeploy: **Railway** (backend: selector, postprocess, new `piexif`
dependency — the Docker build installs it) and **Vercel** (frontend: SaveBar, format
warnings, history removal). No environment variables changed.

## Not tested (needs his iPhone)

- The real iOS share sheet and the actual save into Photos (browser automation cannot drive
  the native sheet). If it ever fails again, the screen now shows the exact error name —
  send a screenshot.
- Photos ordering of PNG/GIF gallery images (no embedded date standard; Photos uses save date).
- TikTok photo posts from the server IP (TikTok bot-checks datacenter IPs unpredictably).

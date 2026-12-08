# Demo — Universal Media Downloader

Single self-contained static demo at `index.html`. No backend, no build step.

Open it directly in a browser (or serve with `python3 -m http.server`).

What it does:
- Paste a URL → platform detected from the domain (YouTube, Instagram, TikTok, X, Facebook, Pinterest, Vimeo, Reddit, SoundCloud, Twitch); invalid URLs and unsupported domains get clear errors.
- URLs containing "gallery" or Instagram/Pinterest → 8-image gallery (picsum.photos images) with select/deselect, Select All / Deselect All, "X of 8 selected", lightbox preview, download disabled at 0 selected, Individual (default) vs ZIP delivery. ZIP is built for real with JSZip (CDN) from fetched image blobs; if that fails it falls back to individual downloads.
- Video-like URLs → format list (1080p/720p/480p/360p + MP3/M4A) with Original/Converted labels and sizes; selecting a format runs a real incremental progress bar, then enables a download button that downloads a clearly-labelled demo sample file.
- `?url=` / `?text=` query params prefill the input (Share Target simulation).
- EN/AR toggle with full RTL, dark/light toggle persisted in localStorage, recent history in localStorage, supported-sites grid, FAQ accordion.

All data is simulated and labelled as demo data. The full app (frontend/ + backend/) analyzes live sources with yt-dlp.

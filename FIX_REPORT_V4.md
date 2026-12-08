# v4 fixes (iPhone PWA trap, TikTok photo posts, errors)

Causes
- Downloads were a plain link to the API file URL. On a standalone iOS PWA (and cross-origin, where `download` is ignored) that navigates the app window to the file, which opens Quick Look with no back button.
- File names: yt-dlp ran with --restrict-filenames, which turns Arabic/emoji titles into "_".
- TikTok /photo/ links: yt-dlp has no extractor for them ("Unsupported URL"), so the live backend failed.

Changes
- Frontend never navigates to a file. Files are fetched into memory (blob). iPhone: tap "Save to Photos / Files" opens the share sheet from a fresh tap; fallback is an in-page preview to press and hold. Elsewhere: blob + download attribute. Covers video, audio, single image, several images, ZIP, "Save file". New components/SaveBar.tsx, lib/share.ts.
- Backend: Unicode-keeping file names (safe_stem), fallback "<platform>-<id>" when nothing readable remains.
- Backend: backend/app/tiktok.py resolves short links (SSRF-checked each hop, tiktok.com only), reads the public share page data for slide images and the sound. Images: select / all / ZIP. Sound: Audio only (m4a). No login, cookies or bypass.
- Clear EN/AR errors (tiktok_photo_blocked, tiktok_photo_unavailable, share sheet failure). Service worker bumped to umd-v4.

Deploy: redeploy BOTH the Railway backend and the Vercel frontend. No new env values.

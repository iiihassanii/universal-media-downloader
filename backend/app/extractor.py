"""yt-dlp extraction via subprocess arg array, never a shell. Timeout 45s per attempt.

Normalizes yt-dlp output into: video+audio options, audio-only options, video-only
options (flagged has_audio=False) and image galleries. DRM-flagged formats are never
offered and nothing here tries to get around login, DRM or any other access control.
Never fakes success: a failed extraction returns a safe error code.
"""
import base64, json, os, re, shutil, subprocess, sys, uuid
from urllib.parse import urlparse
from .security import validate_url, detect_platform

ANALYSIS_TIMEOUT = 45
IMAGE_EXTS = ("jpg", "jpeg", "png", "webp", "gif", "heic", "avif")
_COOKIE_PATH = "/tmp/umd-cookies.txt"
_cookie_state = {"checked": False, "path": None}


def cookies_path():
    """Optional logged-in cookies for the operator's OWN account, set by the server owner via
    YTDLP_COOKIES_FILE (path) or YTDLP_COOKIES_B64 (base64 of a Netscape cookies.txt).
    Cookies are never logged or returned to clients."""
    if _cookie_state["checked"]:
        return _cookie_state["path"]
    _cookie_state["checked"] = True
    p = os.environ.get("YTDLP_COOKIES_FILE")
    if p and os.path.isfile(p):
        _cookie_state["path"] = p
    elif os.environ.get("YTDLP_COOKIES_B64"):
        try:
            data = base64.b64decode(os.environ["YTDLP_COOKIES_B64"])
            fd = os.open(_COOKIE_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            _cookie_state["path"] = _COOKIE_PATH
        except Exception:
            _cookie_state["path"] = None
    return _cookie_state["path"]


def ytdlp_base():
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        return None
    return [sys.executable, "-m", "yt_dlp"]


def _ext_from_url(u: str) -> str:
    ext = os.path.splitext(urlparse(u).path)[1].lower().lstrip(".")
    return ext if ext in IMAGE_EXTS else "jpg"


def _http_url(u):
    return u if isinstance(u, str) and u.startswith(("http://", "https://")) else None


THUMB_IMAGE_PLATFORMS = {"instagram", "pinterest", "x", "facebook", "reddit"}


def _best_image(entry: dict, allow_thumbs: bool = False):
    """(url, width, height) of the largest still image an entry exposes, or None."""
    fmts = [f for f in (entry.get("formats") or []) if isinstance(f, dict)]
    img_fmts = [f for f in fmts if str(f.get("ext") or "").lower() in IMAGE_EXTS and _http_url(f.get("url"))]
    if img_fmts and len(img_fmts) == len(fmts):
        f = max(img_fmts, key=lambda x: (x.get("width") or 0) * (x.get("height") or 0))
        return f["url"], f.get("width"), f.get("height")
    if fmts:  # has real video/audio formats: not an image entry
        return None
    if str(entry.get("ext") or "").lower() in IMAGE_EXTS and _http_url(entry.get("url")):
        return entry["url"], entry.get("width"), entry.get("height")
    if not allow_thumbs:
        return None
    thumbs = [t for t in (entry.get("thumbnails") or []) if isinstance(t, dict) and _http_url(t.get("url"))]
    if thumbs:
        t = max(thumbs, key=lambda x: ((x.get("width") or 0) * (x.get("height") or 0), x.get("preference") or 0))
        if not (t.get("width") or t.get("height")):
            t = thumbs[-1]  # yt-dlp sorts thumbnails worst to best
        return t["url"], t.get("width"), t.get("height")
    if _http_url(entry.get("thumbnail")):
        return entry["thumbnail"], None, None
    return None


def _is_drm(f: dict) -> bool:
    return bool(f.get("has_drm")) or "drm" in str(f.get("format_note") or "").lower() or "drm" in str(f.get("format") or "").lower()


def _classify_format(f: dict):
    """-> 'video_audio' | 'video_only' | 'audio' | None (skip)."""
    if _is_drm(f) or not f.get("format_id"):
        return None
    ext = str(f.get("ext") or "").lower()
    if ext in ("mhtml",) or "storyboard" in str(f.get("format_note") or "").lower() or ext in IMAGE_EXTS:
        return None
    v = f.get("vcodec") or "none"
    a = f.get("acodec") or "none"
    if v == "none" and a == "none":
        # yt-dlp leaves codecs unset for some direct files; treat a known media ext as video+audio
        return "video_audio" if ext in ("mp4", "webm", "mov", "mkv", "flv") else ("audio" if ext in ("mp3", "m4a", "ogg", "wav", "flac", "opus", "aac") else None)
    if v == "none":
        return "audio"
    if a == "none":
        return "video_only"
    return "video_audio"


def _size(f):
    return f.get("filesize") or f.get("filesize_approx")


def build_formats(raw_formats: list) -> list:
    vids, vonly, auds = [], [], []
    for f in raw_formats:
        if not isinstance(f, dict):
            continue
        k = _classify_format(f)
        if k == "audio":
            auds.append(f)
        elif k == "video_only":
            vonly.append(f)
        elif k == "video_audio":
            vids.append(f)
    out = []
    best_audio = max(auds, key=lambda f: f.get("abr") or f.get("tbr") or 0, default=None)
    # Video + audio: one merged (ffmpeg) option per height, capped to that height.
    heights = sorted({f.get("height") for f in vids + vonly if f.get("height")}, reverse=True)
    for h in heights:
        cand_v = [f for f in vonly if (f.get("height") or 0) == h]
        cand_p = [f for f in vids if (f.get("height") or 0) == h]
        size = None
        if cand_v:
            bv = max(cand_v, key=lambda f: f.get("tbr") or 0)
            size = _size(bv)
            if size and best_audio and _size(best_audio):
                size += _size(best_audio)
        elif cand_p:
            size = _size(max(cand_p, key=lambda f: f.get("tbr") or 0))
        # iPhone first: H.264 (avc1/h264) + AAC (mp4a/aac) streams play in Safari and save to
        # Photos; VP9/AV1/Opus merged into MP4 does not. Prefer those streams at this height,
        # fall back to any best stream when the source has none (postprocess then converts).
        at_h = [f for f in vids + vonly if (f.get("height") or 0) <= h]
        ios_v = next((str(f.get("vcodec")) for f in at_h
                      if str(f.get("vcodec") or "").lower().startswith(("avc1", "h264"))), None)
        # codec is reported honestly: "h264" when an iPhone-ready stream exists at this height,
        # otherwise the codec the merge would really deliver (the frontend warns it needs conversion).
        codec_hint = "h264" if ios_v else (max(at_h, key=lambda f: f.get("tbr") or 0, default={}).get("vcodec"))
        sel = (f"bv*[height<={h}][vcodec^=avc1]+ba[acodec^=mp4a]/"
               f"bv*[height<={h}][vcodec^=avc1]+ba[acodec=aac]/"
               f"bv*[height<={h}][vcodec=h264]+ba[acodec^=mp4a]/"
               f"bv*[height<={h}][vcodec=h264]+ba[acodec=aac]/"
               f"bv*[height<={h}][vcodec^=avc1]+ba/"
               f"bv*[height<={h}][vcodec=h264]+ba/"
               f"bv*[height<={h}]+ba[acodec^=mp4a]/"
               f"bv*[height<={h}]+ba[acodec=aac]/"
               f"bv*[height<={h}]+ba/b[height<={h}]/b")
        out.append({"format_id": f"m-{h}", "type": "video", "kind": "video_audio", "container": "mp4",
                    "resolution": f"{h}p", "codec": codec_hint, "bitrate": None, "filesize": size,
                    "has_audio": True, "is_original": False,
                    "selector": sel, "args": ["--merge-output-format", "mp4", "-S", "ext:mp4:m4a"]})
    if not heights and vids:  # no height info (direct files etc.): offer the formats as they are
        for f in sorted(vids, key=lambda f: f.get("tbr") or 0, reverse=True)[:6]:
            out.append({"format_id": str(f["format_id"]), "type": "video", "kind": "video_audio",
                        "container": str(f.get("ext") or "")[:20], "resolution": None, "codec": f.get("vcodec"),
                        "bitrate": f.get("tbr"), "filesize": _size(f), "has_audio": True, "is_original": True})
    # Audio only: MP3 conversion + original audio streams (best per container).
    if vids or vonly or auds:
        out.append({"format_id": "audio-mp3", "type": "audio", "kind": "audio", "container": "mp3", "resolution": None,
                    "codec": "mp3", "bitrate": None, "filesize": None, "has_audio": True, "is_original": False,
                    "selector": "bestaudio/best", "args": ["-x", "--audio-format", "mp3", "--audio-quality", "0"]})
    seen = set()
    for f in sorted(auds, key=lambda f: f.get("abr") or f.get("tbr") or 0, reverse=True):
        ext = str(f.get("ext") or "")
        if ext in seen:
            continue
        seen.add(ext)
        out.append({"format_id": str(f["format_id"]), "type": "audio", "kind": "audio", "container": ext[:20], "resolution": None,
                    "codec": f.get("acodec"), "bitrate": f.get("abr") or f.get("tbr"), "filesize": _size(f),
                    "has_audio": True, "is_original": True})
        if len(seen) >= 3:
            break
    if not auds and (vids or vonly):
        out.append({"format_id": "audio-best", "type": "audio", "kind": "audio", "container": "", "resolution": None,
                    "codec": None, "bitrate": None, "filesize": None, "has_audio": True, "is_original": False,
                    "selector": "bestaudio/best", "args": ["-x"]})
    # Video only (no audio track): clearly flagged, best per (height, container).
    seen = set()
    for f in sorted(vonly, key=lambda f: ((f.get("height") or 0), f.get("tbr") or 0), reverse=True):
        key = (f.get("height"), f.get("ext"))
        if key in seen:
            continue
        seen.add(key)
        h = f.get("height")
        out.append({"format_id": str(f["format_id"]), "type": "video", "kind": "video_only", "container": str(f.get("ext") or "")[:20],
                    "resolution": f"{h}p" if h else None, "codec": f.get("vcodec"), "bitrate": f.get("tbr"),
                    "filesize": _size(f), "has_audio": False, "is_original": True})
        if len(seen) >= 12:
            break
    return out


def _normalize(info: dict, url: str, platform) -> dict:
    media_id = str(uuid.uuid4())
    entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)] if info.get("entries") else []
    slug = (platform or {}).get("slug") or "unknown"
    # Carousel posts (Instagram, X, ...): image slides have no formats, only picture URLs.
    images, video_entries = [], []
    items = entries if entries else [info]
    for i, e in enumerate(items):
        img = _best_image(e, slug in THUMB_IMAGE_PLATFORMS)
        if img:
            headers = {k: v for k, v in (e.get("http_headers") or info.get("http_headers") or {}).items()
                       if k.lower() in ("referer", "user-agent")}
            images.append({"id": f"img-{len(images) + 1}", "position": len(images), "width": img[1], "height": img[2],
                           "ext": _ext_from_url(img[0]), "_url": img[0], "_headers": headers})
        elif e.get("formats"):
            video_entries.append((i + 1, e))
    playlist_item = None
    if video_entries:
        playlist_item, src = video_entries[0]
        if not entries or len(entries) == 1:
            playlist_item = None
    else:
        src = info
    # Non-carousel playlists on other sites: use the first video only.
    raw = (src.get("formats") or []) if video_entries or not images else []
    formats = build_formats(raw)
    if images and not formats:
        media_type = "gallery" if len(images) > 1 else "image"
    elif images:
        media_type = "gallery"
    else:
        media_type = "video" if any(f["kind"] != "audio" for f in formats) else "audio"
    thumb = info.get("thumbnail") or src.get("thumbnail")
    if not _http_url(thumb):
        thumb = None
    duration = src.get("duration")
    title = (info.get("title") or src.get("title") or "Untitled media")[:500]
    return {
        "id": media_id, "platform": slug, "platform_name": (platform or {}).get("name") or "Unknown source",
        "source_url": url, "title": title, "description": (info.get("description") or "")[:2000],
        "thumbnail": thumb, "duration": duration if isinstance(duration, (int, float)) else None,
        "type": media_type, "formats": formats, "images": images, "playlist_item": playlist_item,
        "subtitles": [{"lang": k, "formats": [s.get("ext") for s in v if isinstance(s, dict)][:3]}
                      for k, v in (info.get("subtitles") or {}).items()][:10],
    }


def _run_ytdlp(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=ANALYSIS_TIMEOUT, shell=False)
    except subprocess.TimeoutExpired:
        return None


def _classify(stderr: str, platform_slug: str = "") -> tuple[str, str]:
    """(error_code, sanitized detail): last stderr line, URL query stripped so tokens never leak."""
    raw = [l for l in (stderr or "").strip().splitlines() if l.strip()]
    errs = [l for l in raw if l.startswith("ERROR")]
    detail = (errs[-1] if errs else (raw[-1] if raw else ""))[:300]
    if "?" in detail:
        detail = detail.split("?", 1)[0]
    err = (stderr or "").lower()
    if "sign in to confirm" in err or "not a bot" in err:
        return "source_blocked_bot_check", detail
    if "requested format is not available" in err:
        return "format_not_available", detail
    if platform_slug == "instagram" and ("empty media response" in err or "login" in err or "logged-in" in err
                                         or "rate-limit" in err or "cookies" in err or "no video in this post" in err):
        return "instagram_login_required", detail
    if "sign in to confirm" in err or "not a bot" in err:
        return "source_blocked_bot_check", detail
    if "private" in err or "login" in err or "logged-in" in err or "sign in" in err or "cookies" in err:
        return "private_or_restricted", detail
    if "unsupported url" in err:
        return "unsupported_source", detail
    if "drm" in err:
        return "drm_protected", detail
    if "not available" in err or "removed" in err or "404" in err or "does not exist" in err:
        return "source_unavailable", detail
    if "403" in err or "bot" in err or "429" in err or "too many requests" in err:
        return "source_blocked_bot_check", detail
    return "extraction_failed", detail


def _tiktok_photo_media(url: str, platform):
    from . import tiktok
    ok, res = tiktok.fetch_photo_post(url)
    if not ok:
        return False, res
    headers = {"User-Agent": tiktok.MOBILE_UA, "Referer": "https://www.tiktok.com/"}
    images = [{"id": f"img-{i + 1}", "position": i, "width": im["width"], "height": im["height"],
               "ext": _ext_from_url(im["url"]), "_url": im["url"], "_headers": headers}
              for i, im in enumerate(res["images"])]
    formats = []
    if res["audio_url"]:
        formats.append({"format_id": "tt-audio", "type": "audio", "kind": "audio", "container": "m4a",
                        "resolution": None, "codec": None, "bitrate": None, "filesize": None, "has_audio": True,
                        "is_original": True, "direct_url": res["audio_url"], "direct_headers": headers})
    return True, {"id": str(uuid.uuid4()), "platform": "tiktok", "platform_name": (platform or {}).get("name") or "TikTok",
                  "source_url": url, "title": res["title"], "description": res["description"][:2000],
                  "thumbnail": None, "duration": res["duration"] if isinstance(res["duration"], (int, float)) else None,
                  "type": "gallery" if len(images) > 1 or formats else "image", "formats": formats, "images": images,
                  "playlist_item": None, "subtitles": [], "extractor_args": None}


def extract(url: str):
    """Returns (ok, media_or_error). ok=False -> {'error_code': ...}."""
    try:
        url = validate_url(url)
    except ValueError as e:
        return False, {"error_code": getattr(e, "code", "invalid_url")}
    platform = detect_platform(url)
    slug = (platform or {}).get("slug")
    if slug == "tiktok":
        from . import tiktok
        try:
            url = tiktok.resolve_url(url)  # short links (vt./vm.) -> canonical, SSRF-checked per hop
        except ValueError as e:
            return False, {"error_code": getattr(e, "code", "invalid_url")}
        if tiktok.is_photo_url(url):
            return _tiktok_photo_media(url, platform)
    base = ytdlp_base()
    if not base:
        return False, {"error_code": "extractor_unavailable"}
    common = ["--dump-single-json", "--socket-timeout", "15", "--playlist-items", "1-30",
              "--ignore-no-formats-error"]
    ck = cookies_path()
    if ck:
        common += ["--cookies", ck]
    attempts = [common + ["--no-playlist"] if slug == "youtube" else common]
    if slug == "youtube":
        attempts.append(common + ["--no-playlist", "--extractor-args", "youtube:player_client=android"])
    if slug in (None, "direct"):
        attempts.append(common + ["--no-playlist", "--force-generic-extractor"])
    last_code, last_detail = "extraction_failed", ""
    for args in attempts:
        proc = _run_ytdlp(base + args + [url])
        if proc is None:
            return False, {"error_code": "analysis_timeout"}
        if proc.returncode == 0 and (proc.stdout or "").strip():
            try:
                info = json.loads(proc.stdout.strip())
            except Exception:
                info = None
            if info:
                media = _normalize(info, url, platform)
                media["extractor_args"] = args[args.index("--extractor-args") + 1] if "--extractor-args" in args else None
                if media["formats"] or media["images"]:
                    return True, media
                # yt-dlp answered but exposed nothing downloadable (typical for login-gated Instagram)
                code, detail = _classify(proc.stderr, slug or "")
                if code == "extraction_failed":
                    code = "instagram_login_required" if slug == "instagram" else "no_downloadable_media"
                    detail = detail or "The source answered but exposed no downloadable media."
                last_code, last_detail = code, detail
                if code in ("source_blocked_bot_check",) and slug == "youtube" and args is not attempts[-1]:
                    continue
                break
        code, detail = _classify(proc.stderr, slug or "")
        if not last_detail or last_code in ("extraction_failed",):
            last_code, last_detail = code, detail
        if last_code in ("private_or_restricted", "unsupported_source", "source_unavailable", "instagram_login_required", "drm_protected"):
            break
    return False, {"error_code": last_code, "error_detail": last_detail}

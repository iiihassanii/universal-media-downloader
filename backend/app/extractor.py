"""yt-dlp extraction via subprocess arg array — never shell. Timeout 45s.
Falls back gracefully to a failed status with a safe error code; never fakes success."""
import json, shutil, subprocess, uuid
from .security import validate_url, detect_platform

ANALYSIS_TIMEOUT = 45

def _normalize(info: dict, url: str, platform) -> dict:
    media_id = str(uuid.uuid4())
    title = (info.get("title") or "Untitled media")[:500]
    thumb = info.get("thumbnail")
    if thumb and not str(thumb).startswith(("http://", "https://")):
        thumb = None
    duration = info.get("duration")
    formats = []
    for f in (info.get("formats") or [])[:60]:
        if not isinstance(f, dict):
            continue
        fid = str(f.get("format_id") or "")
        if not fid:
            continue
        vcodec = (f.get("vcodec") or "none")
        acodec = (f.get("acodec") or "none")
        is_audio = vcodec == "none" and acodec != "none"
        height = f.get("height")
        formats.append({
            "format_id": fid,
            "type": "audio" if is_audio else "video",
            "container": str(f.get("ext") or "")[:20],
            "resolution": f"{height}p" if height else None,
            "codec": vcodec if not is_audio else acodec,
            "bitrate": f.get("tbr"),
            "filesize": f.get("filesize") or f.get("filesize_approx"),
            "has_audio": acodec != "none",
            "is_original": True,
        })
    # Best-audio pseudo-format when formats exist
    if formats and not any(f["type"] == "audio" for f in formats):
        formats.append({"format_id": "bestaudio", "type": "audio", "container": "m4a",
                        "resolution": None, "codec": None, "bitrate": None, "filesize": None,
                        "has_audio": True, "is_original": False})
    images = []
    # Gallery: yt-dlp thumbnails are not gallery images; entries of a playlist/album
    # or 'entries' with thumbnails are exposed only when the extractor reports them.
    # Single-image posts surface via _type == 'image' handling below.
    media_type = "video"
    if info.get("_type") == "image" or (info.get("ext") in ("jpg", "jpeg", "png", "webp", "gif") and not formats):
        media_type = "image"
    elif not formats and info.get("thumbnails"):
        media_type = "image"
    return {
        "id": media_id, "platform": (platform or {}).get("slug") or "unknown",
        "platform_name": (platform or {}).get("name") or "Unknown source",
        "source_url": url, "title": title, "description": (info.get("description") or "")[:2000],
        "thumbnail": thumb, "duration": duration if isinstance(duration, (int, float)) else None,
        "type": media_type, "formats": formats, "images": images,
        "subtitles": [{"lang": k, "formats": [s.get("ext") for s in v if isinstance(s, dict)][:3]}
                      for k, v in (info.get("subtitles") or {}).items()][:10],
    }

def _run_ytdlp(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=ANALYSIS_TIMEOUT, shell=False)
    except subprocess.TimeoutExpired:
        return None

def _classify(stderr: str) -> tuple[str, str]:
    """(error_code, sanitized detail) — detail is the last line of stderr,
    truncated, with any URL query stripped so tokens never leak."""
    raw = (stderr or "").strip().splitlines()
    detail = raw[-1][:300] if raw else ""
    # Strip anything that looks like a URL with a query string.
    if "?" in detail:
        detail = detail.split("?", 1)[0]
    err = (stderr or "").lower()
    if "sign in to confirm" in err or "not a bot" in err:
        return "source_blocked_bot_check", detail
    if "private" in err or "login" in err or "logged-in" in err or "sign in" in err:
        return "private_or_restricted", detail
    if "unsupported url" in err:
        return "unsupported_source", detail
    if "not available" in err or "removed" in err or "404" in err:
        return "source_unavailable", detail
    if "sign in to confirm" in err or "bot" in err or "403" in err:
        return "source_blocked_bot_check", detail
    return "extraction_failed", detail

def extract(url: str) -> dict:
    """Returns (ok, media_or_error). ok=False -> {'error_code': ...}."""
    try:
        url = validate_url(url)
    except ValueError as e:
        return False, {"error_code": getattr(e, "code", "invalid_url")}
    platform = detect_platform(url)
    ytdlp = shutil.which("yt-dlp")
    if ytdlp:
        base = [ytdlp]
    else:
        import sys
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            return False, {"error_code": "extractor_unavailable"}
        base = [sys.executable, "-m", "yt_dlp"]
    # Attempt 1: default client. Attempt 2 (YouTube only): Android player
    # client — the web client is the one datacenter IPs most often get
    # bot-checked on. Attempt 3: generic extractor, no playlist.
    attempts = [
        ["--no-playlist", "--dump-json", "--no-warnings",
         "--socket-timeout", "15", "--max-downloads", "1"],
    ]
    if (platform or {}).get("slug") == "youtube":
        attempts.append(["--no-playlist", "--dump-json", "--no-warnings",
                         "--socket-timeout", "15", "--max-downloads", "1",
                         "--extractor-args", "youtube:player_client=android"])
    attempts.append(["--no-playlist", "--dump-json", "--no-warnings",
                     "--socket-timeout", "15", "--max-downloads", "1",
                     "--force-generic-extractor"])
    last_code, last_detail = "extraction_failed", ""
    for args in attempts:
        proc = _run_ytdlp(base + args + [url])
        if proc is None:
            return False, {"error_code": "analysis_timeout"}
        # --max-downloads 1 makes yt-dlp exit 101 ("max downloads reached") even
        # when --dump-json succeeded. Treat 0 and 101 as success if JSON came out.
        if proc.returncode in (0, 101) and (proc.stdout or "").strip():
            try:
                info = json.loads(proc.stdout.strip().splitlines()[0])
            except Exception:
                info = None
            if info:
                return True, _normalize(info, url, platform)
        code, detail = _classify(proc.stderr)
        # Keep the first meaningful error; the generic fallback usually just
        # says "Unsupported URL" and would hide the real cause (e.g. bot check).
        if not last_detail or last_code == "extraction_failed":
            last_code, last_detail = code, detail
        # Private / removed / unsupported: retrying will not help.
        if last_code in ("private_or_restricted", "unsupported_source", "source_unavailable"):
            break
    return False, {"error_code": last_code, "error_detail": last_detail}

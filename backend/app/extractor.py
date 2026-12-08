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

def extract(url: str) -> dict:
    """Returns (ok, media_or_error). ok=False -> {'error_code': ...}."""
    try:
        url = validate_url(url)
    except ValueError as e:
        return False, {"error_code": getattr(e, "code", "invalid_url")}
    platform = detect_platform(url)
    ytdlp = shutil.which("yt-dlp")
    if ytdlp:
        cmd = [ytdlp, "--no-playlist", "--dump-json", "--no-warnings",
               "--socket-timeout", "15", "--max-downloads", "1", url]
    else:
        # Fallback: yt-dlp installed as a Python package but not on PATH
        import sys
        try:
            import yt_dlp  # noqa: F401
        except ImportError:
            return False, {"error_code": "extractor_unavailable"}
        cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist", "--dump-json", "--no-warnings",
               "--socket-timeout", "15", "--max-downloads", "1", url]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=ANALYSIS_TIMEOUT, shell=False)
    except subprocess.TimeoutExpired:
        return False, {"error_code": "analysis_timeout"}
    except Exception:
        return False, {"error_code": "extraction_failed"}
    if proc.returncode != 0:
        err = (proc.stderr or "").lower()
        if "private" in err or "login" in err or "sign in" in err:
            code = "private_or_restricted"
        elif "unsupported url" in err:
            code = "unsupported_source"
        elif "not available" in err or "removed" in err or "404" in err:
            code = "source_unavailable"
        else:
            code = "extraction_failed"
        return False, {"error_code": code}
    try:
        info = json.loads(proc.stdout)
    except Exception:
        return False, {"error_code": "extraction_failed"}
    return True, _normalize(info, url, platform)

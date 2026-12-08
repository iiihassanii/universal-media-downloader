"""TikTok photo / slideshow posts (tiktok.com/@user/photo/ID, short vt./vm. links).

yt-dlp does not support /photo/ URLs, so this reads the PUBLIC share page that TikTok serves to
anyone without logging in (the embedded page data lists the slide image URLs and the sound).
No login, cookies, signature tricks or DRM are involved. If TikTok serves a bot check or an empty
page (common for datacenter IPs), we return a clear error code and never pretend it worked.
"""
import json, re
from urllib.parse import urlparse
import httpx
from .security import validate_url

MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
SHORT_HOSTS = {"vt.tiktok.com", "vm.tiktok.com", "m.tiktok.com", "www.tiktok.com", "tiktok.com"}
_DATA_RE = re.compile(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', re.S)


def _is_tiktok_host(host: str) -> bool:
    host = (host or "").lower()
    return host == "tiktok.com" or host.endswith(".tiktok.com")


def resolve_url(url: str, max_hops: int = 5) -> str:
    """Follow redirects by hand; every hop is SSRF-validated and must stay on tiktok.com."""
    cur = validate_url(url)
    if not _is_tiktok_host(urlparse(cur).hostname):
        return cur
    with httpx.Client(follow_redirects=False, timeout=httpx.Timeout(15.0, connect=8.0),
                      headers={"User-Agent": MOBILE_UA}) as c:
        for _ in range(max_hops):
            path = urlparse(cur).path
            if "/photo/" in path or "/video/" in path:
                return cur
            try:
                r = c.get(cur)
            except httpx.HTTPError:
                return cur
            loc = r.headers.get("location")
            if r.status_code in (301, 302, 303, 307, 308) and loc:
                nxt = str(httpx.URL(cur).join(loc))
                validate_url(nxt)
                if not _is_tiktok_host(urlparse(nxt).hostname):
                    return cur
                cur = nxt
                continue
            break
    return cur


def is_photo_url(url: str) -> bool:
    return "/photo/" in urlparse(url).path


def _parse_item(html: str):
    m = _DATA_RE.search(html or "")
    if not m:
        return None
    try:
        scope = json.loads(m.group(1)).get("__DEFAULT_SCOPE__", {})
    except Exception:
        return None
    for key in ("webapp.reflow.video.detail", "webapp.video-detail"):
        det = scope.get(key)
        if isinstance(det, dict):
            item = (det.get("itemInfo") or {}).get("itemStruct")
            if isinstance(item, dict):
                return item
    return None


def _first_url(lst):
    for u in lst or []:
        if isinstance(u, str) and u.startswith("https://"):
            return u
    return None


def fetch_photo_post(url: str):
    """-> (True, dict) with title/author/images/audio or (False, {'error_code': ...})."""
    try:
        with httpx.Client(follow_redirects=False, timeout=httpx.Timeout(20.0, connect=8.0),
                          headers={"User-Agent": MOBILE_UA, "Accept-Language": "en-US,en;q=0.8"}) as c:
            cur = url
            r = None
            for _ in range(4):
                validate_url(cur)
                if not _is_tiktok_host(urlparse(cur).hostname):
                    return False, {"error_code": "tiktok_photo_unavailable"}
                r = c.get(cur)
                loc = r.headers.get("location")
                if r.status_code in (301, 302, 303, 307, 308) and loc:
                    cur = str(httpx.URL(cur).join(loc)); continue
                break
            if r is None or r.status_code in (403, 429):
                return False, {"error_code": "tiktok_photo_blocked"}
            if r.status_code == 404:
                return False, {"error_code": "source_unavailable"}
            if r.status_code != 200:
                return False, {"error_code": "tiktok_photo_unavailable"}
            html = r.text
    except ValueError as e:
        return False, {"error_code": getattr(e, "code", "invalid_url")}
    except httpx.HTTPError:
        return False, {"error_code": "tiktok_photo_unavailable"}
    item = _parse_item(html)
    if not item:
        return False, {"error_code": "tiktok_photo_blocked"}
    post = item.get("imagePost") or {}
    images = []
    for im in post.get("images") or []:
        u = _first_url(((im or {}).get("imageURL") or {}).get("urlList"))
        if u:
            images.append({"url": u, "width": im["imageURL"].get("imageWidth") or im.get("imageWidth"),
                           "height": im["imageURL"].get("imageHeight") or im.get("imageHeight")})
    if not images:
        return False, {"error_code": "tiktok_photo_unavailable"}
    music = item.get("music") or {}
    audio_url = _first_url([music.get("playUrl")])
    author = (item.get("author") or {}).get("uniqueId") or ""
    desc = (item.get("desc") or "").strip()
    cover = _first_url(((post.get("cover") or {}).get("urlList")))
    short = re.split(r"[\n.!؟?]", desc, maxsplit=1)[0].strip() if desc else ""
    if len(short) > 80:
        short = short[:80].rsplit(" ", 1)[0] + "…"
    return True, {"title": (short or (f"TikTok @{author}" if author else "TikTok photo post")),
                  "description": desc, "images": images, "audio_url": audio_url,
                  "audio_title": music.get("title") or "", "duration": music.get("duration"),
                  "thumbnail": cover or images[0]["url"]}

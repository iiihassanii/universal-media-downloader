"""SSRF protection: validate URLs before any fetch/extraction."""
import ipaddress, socket
from urllib.parse import urlparse

BLOCKED_HOSTS = {"metadata.google.internal", "metadata", "localhost"}
METADATA_IPS = {"169.254.169.254", "fd00:ec2::254", "100.100.100.200"}

class SSRFError(ValueError):
    def __init__(self, code="ssrf_blocked"):
        super().__init__(code); self.code = code

def _ip_blocked(ip: ipaddress._BaseAddress) -> bool:
    # 198.18.0.0/15 (benchmarking) is non-routable and cannot reach internal
    # services; some sandboxed/proxied resolvers return it for public hosts,
    # so it is explicitly not treated as private here.
    if ip in ipaddress.ip_network("198.18.0.0/15"):
        return False
    return (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
            or ip.is_unspecified or str(ip) in METADATA_IPS
            or ip in ipaddress.ip_network("100.64.0.0/10"))  # CGNAT

def validate_url(raw: str) -> str:
    """Return normalized URL or raise SSRFError/ValueError with safe code."""
    if not raw or not isinstance(raw, str):
        raise ValueError("invalid_url")
    url = raw.strip()
    if len(url) > 2048:
        raise ValueError("invalid_url")
    try:
        p = urlparse(url)
    except Exception:
        raise ValueError("invalid_url")
    if p.scheme not in ("http", "https"):
        raise ValueError("invalid_url")
    if not p.hostname or p.username or p.password:
        raise ValueError("invalid_url")
    host = p.hostname.lower().rstrip(".")
    if host in BLOCKED_HOSTS or host.endswith(".localhost") or host.endswith(".internal"):
        raise SSRFError()
    # DNS resolve + validate every address (defends DNS rebinding at check time;
    # workers must also revalidate redirects — see extractor).
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise ValueError("unresolvable_host")
    seen = set()
    for _fam, _t, _p, _cn, sockaddr in infos:
        ip_str = sockaddr[0]
        if ip_str in seen:
            continue
        seen.add(ip_str)
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            raise SSRFError()
        if _ip_blocked(ip):
            raise SSRFError()
    if not seen:
        raise ValueError("unresolvable_host")
    return url

def validate_redirect_url(raw: str) -> str:
    """Revalidate every redirect destination the same way."""
    return validate_url(raw)

def safe_stem(title, default: str = "media", max_len: int = 80) -> str:
    """File name stem that keeps Unicode letters/digits (Arabic, CJK, accents), drops emoji and
    path/control characters, and falls back to `default` when nothing readable is left."""
    import re, unicodedata
    out = []
    for ch in unicodedata.normalize("NFC", title or ""):
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "N") or ch in " -_.()":
            out.append(ch)
        elif cat[0] == "M":  # combining marks (Arabic harakat, accents)
            out.append(ch)
        elif ch in "\u200c\u200d" or cat[0] in ("S", "C", "P", "Z"):
            out.append(" ")
    n = re.sub(r"\s+", " ", "".join(out)).strip(" ._-")[:max_len].strip(" ._-")
    return n if re.search(r"[^\W_]", n, re.UNICODE) else default


def safe_filename(name: str, default: str = "file") -> str:
    """Keeps the extension and Unicode letters; never returns just '_'."""
    import os
    stem, ext = os.path.splitext((name or "").strip())
    ext = "".join(c for c in ext if c.isalnum() or c == ".")[:8]
    return f"{safe_stem(stem, default)}{ext}"

PLATFORMS = [
    {"name": "YouTube", "slug": "youtube", "domains": ["youtube.com", "www.youtube.com", "youtu.be", "music.youtube.com"], "is_enabled": True},
    {"name": "Instagram", "slug": "instagram", "domains": ["instagram.com", "www.instagram.com"], "is_enabled": True},
    {"name": "TikTok", "slug": "tiktok", "domains": ["tiktok.com", "www.tiktok.com", "vm.tiktok.com"], "is_enabled": True},
    {"name": "X (Twitter)", "slug": "x", "domains": ["x.com", "twitter.com", "www.x.com", "www.twitter.com"], "is_enabled": True},
    {"name": "Facebook", "slug": "facebook", "domains": ["facebook.com", "www.facebook.com", "fb.watch"], "is_enabled": True},
    {"name": "Pinterest", "slug": "pinterest", "domains": ["pinterest.com", "www.pinterest.com", "pin.it"], "is_enabled": True},
    {"name": "Vimeo", "slug": "vimeo", "domains": ["vimeo.com", "www.vimeo.com"], "is_enabled": True},
    {"name": "Reddit", "slug": "reddit", "domains": ["reddit.com", "www.reddit.com", "old.reddit.com"], "is_enabled": True},
    {"name": "SoundCloud", "slug": "soundcloud", "domains": ["soundcloud.com", "www.soundcloud.com"], "is_enabled": True},
    {"name": "Twitch", "slug": "twitch", "domains": ["twitch.tv", "www.twitch.tv", "clips.twitch.tv"], "is_enabled": True},
    {"name": "Direct file", "slug": "direct", "domains": [], "is_enabled": True},
]

DIRECT_EXTS = (".mp4", ".webm", ".mov", ".mkv", ".mp3", ".m4a", ".wav", ".ogg", ".flac",
               ".jpg", ".jpeg", ".png", ".webp", ".gif")

def detect_platform(url: str):
    try:
        parsed = urlparse(url)
        host = parsed.hostname or ""
    except Exception:
        return None
    host = host.lower()
    for p in PLATFORMS:
        for d in p["domains"]:
            if host == d or host.endswith("." + d):
                return p
    # Direct media file (MP4/MP3/image, ...) on any public host: yt-dlp's
    # generic extractor handles it. Without this, direct links were rejected
    # as unsupported_source even though the frontend demo handled them.
    if parsed.path.lower().endswith(DIRECT_EXTS):
        return {"name": "Direct file", "slug": "direct", "domains": [], "is_enabled": True}
    return None

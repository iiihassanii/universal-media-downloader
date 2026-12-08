"""Per-client rate limits (spec §7.3). Privacy-preserving: hash of client key, no raw IP stored."""
import hashlib, hmac, os, time
from collections import defaultdict, deque

SECRET = os.environ.get("RATE_LIMIT_SECRET", "dev-only-change-me")
LIMITS = {"analyze": (int(os.environ.get("RATE_ANALYZE_PER_MIN", "10")), 60), "download": (int(os.environ.get("RATE_DOWNLOAD_PER_MIN", "8")), 60)}  # (max, window seconds)
MAX_CONCURRENT = int(os.environ.get("MAX_CONCURRENT_DOWNLOADS", "3"))
MAX_OUTPUT_BYTES = 500 * 1024 * 1024

_buckets = defaultdict(deque)  # (hashed_key, action) -> deque[timestamps]
_active = defaultdict(int)     # hashed_key -> running jobs

def client_key(request) -> str:
    raw = (request.headers.get("x-forwarded-for") or request.client.host if request.client else "unknown").split(",")[0].strip()
    return hmac.new(SECRET.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]

def check(action: str, key: str) -> bool:
    limit, window = LIMITS[action]
    now = time.time()
    q = _buckets[(key, action)]
    while q and q[0] <= now - window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True

def acquire_slot(key: str) -> bool:
    if _active[key] >= MAX_CONCURRENT:
        return False
    _active[key] += 1
    return True

def release_slot(key: str):
    _active[key] = max(0, _active[key] - 1)

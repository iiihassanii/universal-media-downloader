"""In-memory job stores + atomic state machines (spec §5.4)."""
import threading, uuid
from datetime import datetime, timezone, timedelta

ANALYSIS_TRANSITIONS = {
    "queued": {"running", "failed", "expired"},
    "running": {"completed", "failed", "expired"},
    "completed": {"expired"},
    "failed": {"expired"},
    "expired": set(),
}
DOWNLOAD_TRANSITIONS = {
    "queued": {"preparing", "failed", "cancelled", "expired"},
    "preparing": {"downloading", "failed", "cancelled", "expired"},
    "downloading": {"processing", "failed", "cancelled", "expired"},
    "processing": {"completed", "failed", "cancelled", "expired"},
    "completed": {"expired"},
    "failed": {"expired"},
    "cancelled": {"expired"},
    "expired": set(),
}

class InvalidTransition(ValueError):
    pass

class JobStore:
    def __init__(self):
        self._lock = threading.Lock()
        self.analysis = {}   # id -> dict
        self.downloads = {}  # id -> dict
        self.media = {}      # id -> dict (sanitized media + formats + images)

    def _new(self, kind):
        now = datetime.now(timezone.utc)
        return {"id": str(uuid.uuid4()), "status": "queued", "progress": 0.0,
                "created_at": now.isoformat(), "expires_at": (now + timedelta(hours=1)).isoformat(),
                "error_code": None, "attempts": 0}

    def create_analysis(self, url, platform):
        with self._lock:
            j = self._new("analysis"); j.update({"url": url, "platform": platform, "media_id": None})
            self.analysis[j["id"]] = j; return dict(j)

    def create_download(self, media_id, **kw):
        with self._lock:
            j = self._new("download"); j.update({"media_id": media_id, **kw, "files": []})
            self.downloads[j["id"]] = j; return dict(j)

    def transition(self, store_name, job_id, to, *, progress=None, error_code=None, extra=None):
        table = getattr(self, store_name)
        allowed = ANALYSIS_TRANSITIONS if store_name == "analysis" else DOWNLOAD_TRANSITIONS
        with self._lock:
            job = table.get(job_id)
            if not job:
                raise KeyError(job_id)
            if to not in allowed[job["status"]]:
                raise InvalidTransition(f"{job['status']} -> {to} not allowed")
            job["status"] = to
            if progress is not None: job["progress"] = max(0.0, min(100.0, float(progress)))
            if error_code is not None: job["error_code"] = error_code
            if extra: job.update(extra)
            if to in ("completed", "failed", "cancelled"):
                job["completed_at"] = datetime.now(timezone.utc).isoformat()
            return dict(job)

    def transition_progress(self, store_name, job_id, progress):
        """Update progress only (no state change) while a job is running."""
        with self._lock:
            job = getattr(self, store_name).get(job_id)
            if job and job["status"] not in ("completed", "failed", "cancelled", "expired"):
                job["progress"] = max(0.0, min(100.0, float(progress)))

    def prune(self, max_age_hours=2):
        """Drop old in-memory jobs/media so a long-running server does not leak memory."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
        with self._lock:
            for table in (self.analysis, self.downloads):
                for k in [k for k, v in table.items() if datetime.fromisoformat(v["created_at"]) < cutoff]:
                    del table[k]
            for k in [k for k, v in self.media.items() if datetime.fromisoformat(v.get("_created", cutoff.isoformat())) < cutoff]:
                del self.media[k]

    def get(self, store_name, job_id):
        with self._lock:
            j = getattr(self, store_name).get(job_id)
            return dict(j) if j else None

    def put_media(self, media):
        with self._lock:
            media["_created"] = datetime.now(timezone.utc).isoformat()
            self.media[media["id"]] = media; return dict(media)

    def get_media(self, media_id):
        with self._lock:
            m = self.media.get(media_id)
            return dict(m) if m else None

STORE = JobStore()

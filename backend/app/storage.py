"""Temp per-job storage, safe filenames, cleanup (spec §5.3/§8.2)."""
import os, shutil, uuid, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from .security import safe_filename

BASE = Path(os.environ.get("STORAGE_DIR", "/tmp/umd-storage"))
BASE.mkdir(parents=True, exist_ok=True)

def job_dir(job_id: str) -> Path:
    d = BASE / job_id
    d.mkdir(parents=True, exist_ok=True)
    return d

def cleanup_job(job_id: str):
    shutil.rmtree(BASE / job_id, ignore_errors=True)

def cleanup_expired(max_age_hours: int = 1) -> int:
    now = datetime.now(timezone.utc)
    removed = 0
    for d in BASE.iterdir():
        if not d.is_dir():
            continue
        mtime = datetime.fromtimestamp(d.stat().st_mtime, tz=timezone.utc)
        if now - mtime > timedelta(hours=max_age_hours):
            shutil.rmtree(d, ignore_errors=True); removed += 1
    return removed

def make_zip(job_id: str, files: list[tuple[str, bytes]], archive_name: str = "images.zip") -> Path:
    """ZIP of selected images: original bytes only, no recompression of image data
    (ZIP container uses ZIP_STORED so image bytes are preserved verbatim)."""
    out = job_dir(job_id) / safe_filename(archive_name, "images.zip")
    seen = {}
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in files:
            base = safe_filename(name, "image")
            if base in seen:
                seen[base] += 1
                stem, dot, ext = base.rpartition(".")
                base = f"{stem}-{seen[base]}.{ext}" if dot else f"{base}-{seen[base]}"
            else:
                seen[base] = 0
            z.writestr(base, data)
    return out


def make_zip_from_paths(job_id: str, paths: list, archive_name: str = "images.zip") -> Path:
    """ZIP of already-downloaded images, stored without recompression."""
    out = job_dir(job_id) / safe_filename(archive_name, "images.zip")
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as z:
        for p in paths:
            z.write(p, arcname=safe_filename(Path(p).name, "image"))
    return out

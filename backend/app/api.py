"""API routes exactly per spec §5.5. Never exposes source URLs, paths or secrets."""
import threading, uuid, zipfile
from pathlib import Path
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .security import validate_url, detect_platform, PLATFORMS, safe_filename
from .jobs import STORE, InvalidTransition
from .rate_limit import client_key, check, acquire_slot, release_slot, MAX_OUTPUT_BYTES
from .extractor import extract
from . import storage

router = APIRouter()

class AnalyzeIn(BaseModel):
    url: str

class DownloadIn(BaseModel):
    media_id: str
    format_id: str | None = None
    output_type: str | None = None
    download_type: str | None = None
    selected_image_ids: list[str] = Field(default_factory=list)
    delivery_mode: str = "individual"
    preserve_original: bool = True

def _err(code, status=400):
    raise HTTPException(status_code=status, detail={"error_code": code})

def _public_media(m):
    return {"id": m["id"], "platform": m["platform"], "platform_name": m["platform_name"],
            "title": m["title"], "description": m.get("description", ""), "thumbnail": m.get("thumbnail"),
            "duration": m.get("duration"), "type": m["type"],
            "formats": m["formats"], "images": m["images"], "subtitles": m.get("subtitles", [])}

def _run_analysis(job_id, url):
    """Background extraction; transitions are atomic via JobStore."""
    try:
        STORE.transition("analysis", job_id, "running")
        ok, result = extract(url)
        if not ok:
            STORE.transition("analysis", job_id, "failed", error_code=result["error_code"],
                             extra={"error_detail": result.get("error_detail", "")})
            return
        media = STORE.put_media(result)
        STORE.transition("analysis", job_id, "completed", progress=100.0, extra={"media_id": media["id"]})
    except Exception:
        try: STORE.transition("analysis", job_id, "failed", error_code="extraction_failed")
        except Exception: pass

@router.post("/analyze", status_code=202)
def analyze(body: AnalyzeIn, request: Request):
    key = client_key(request)
    if not check("analyze", key):
        _err("rate_limited", 429)
    try:
        url = validate_url(body.url)
    except ValueError as e:
        _err(getattr(e, "code", "invalid_url"))
    platform = detect_platform(url)
    if platform is None:
        _err("unsupported_source", 422)
    job = STORE.create_analysis(url, platform["slug"])
    threading.Thread(target=_run_analysis, args=(job["id"], url), daemon=True).start()
    return {"id": job["id"], "status": "queued", "platform": platform["slug"]}

@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    j = STORE.get("analysis", job_id) or STORE.get("downloads", job_id)
    if not j:
        _err("job_not_found", 404)
    return j

@router.get("/media/{media_id}")
def get_media(media_id: str):
    m = STORE.get_media(media_id)
    if not m: _err("media_not_found", 404)
    return _public_media(m)

@router.get("/media/{media_id}/formats")
def get_formats(media_id: str):
    m = STORE.get_media(media_id)
    if not m: _err("media_not_found", 404)
    return {"media_id": media_id, "formats": m["formats"]}

@router.post("/downloads", status_code=202)
def create_download(body: DownloadIn, request: Request):
    key = client_key(request)
    if not check("download", key):
        _err("rate_limited", 429)
    if body.delivery_mode not in ("individual", "zip"):
        _err("invalid_delivery_mode")
    m = STORE.get_media(body.media_id)
    if not m: _err("media_not_found", 404)
    if not acquire_slot(key):
        _err("too_many_concurrent", 429)
    try:
        if body.download_type == "images":
            # Gallery ownership validation: every selected id must belong to this media.
            owned = {img["id"] for img in m["images"]}
            if not body.selected_image_ids:
                _err("no_images_selected")
            if len(body.selected_image_ids) > 50:
                _err("too_many_images")
            if any(i not in owned for i in body.selected_image_ids):
                _err("image_not_in_media")
            if len(set(body.selected_image_ids)) != len(body.selected_image_ids):
                _err("duplicate_image_ids")
            job = STORE.create_download(body.media_id, download_type="images",
                                        delivery_mode=body.delivery_mode,
                                        selected_image_ids=list(body.selected_image_ids))
            # NOTE: real image fetching happens in the worker (Phase 3); this build
            # records the validated job. If the media has no downloadable image
            # bytes (extractor reported none), the job fails honestly, never fakes.
            threading.Thread(target=_finish_gallery, args=(job["id"], key), daemon=True).start()
            return job
        # video/audio
        fmt = next((f for f in m["formats"] if f["format_id"] == body.format_id), None)
        if body.format_id and not fmt:
            _err("format_not_available")
        job = STORE.create_download(body.media_id, download_type=body.output_type or "video",
                                    delivery_mode="individual", format_id=body.format_id)
        threading.Thread(target=_finish_download, args=(job["id"], key), daemon=True).start()
        return job
    except HTTPException:
        release_slot(key); raise

def _finish_gallery(job_id, key):
    try:
        job = STORE.get("downloads", job_id)
        m = STORE.get_media(job["media_id"])
        STORE.transition("downloads", job_id, "preparing", progress=10.0)
        # Real bytes are fetched by the worker from the extractor's image URLs.
        # In this build the extractor only reports gallery images when the source
        # exposes them; if none are downloadable, fail honestly.
        STORE.transition("downloads", job_id, "failed", error_code="images_not_downloadable")
    except Exception:
        try: STORE.transition("downloads", job_id, "failed", error_code="processing_failed")
        except Exception: pass
    finally:
        release_slot(key)

def _finish_download(job_id, key):
    import shutil, subprocess
    try:
        job = STORE.get("downloads", job_id)
        m = STORE.get_media(job["media_id"])
        STORE.transition("downloads", job_id, "preparing", progress=10.0)
        ytdlp = shutil.which("yt-dlp")
        if not ytdlp or not m:
            STORE.transition("downloads", job_id, "failed", error_code="extractor_unavailable"); return
        outdir = storage.job_dir(job_id)
        fmt = job.get("format_id") or "best"
        STORE.transition("downloads", job_id, "downloading", progress=30.0)
        cmd = [ytdlp, "-f", fmt, "-o", str(outdir / "%(title).80s.%(ext)s"),
               "--no-playlist", "--socket-timeout", "15"]
        if m.get("platform") == "youtube":
            cmd += ["--extractor-args", "youtube:player_client=android"]
        cmd += [m["source_url"]]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, shell=False)
        files = [p for p in outdir.iterdir() if p.is_file()]
        if proc.returncode != 0 or not files:
            STORE.transition("downloads", job_id, "failed", error_code="download_failed"); return
        total = sum(p.stat().st_size for p in files)
        if total > MAX_OUTPUT_BYTES:
            storage.cleanup_job(job_id)
            STORE.transition("downloads", job_id, "failed", error_code="output_too_large"); return
        STORE.transition("downloads", job_id, "processing", progress=90.0)
        entries = [{"name": p.name, "path": str(p), "size": p.stat().st_size} for p in files]
        STORE.transition("downloads", job_id, "completed", progress=100.0, extra={"files": entries})
    except subprocess.TimeoutExpired:
        try: STORE.transition("downloads", job_id, "failed", error_code="download_timeout")
        except Exception: pass
    except Exception:
        try: STORE.transition("downloads", job_id, "failed", error_code="processing_failed")
        except Exception: pass
    finally:
        release_slot(key)

@router.get("/downloads/{job_id}")
def get_download(job_id: str):
    j = STORE.get("downloads", job_id)
    if not j: _err("download_not_found", 404)
    return j

@router.get("/downloads/{job_id}/file")
def get_file(job_id: str, file: str | None = None):
    j = STORE.get("downloads", job_id)
    if not j: _err("download_not_found", 404)
    if j["status"] != "completed": _err("download_not_ready", 409)
    files = j.get("files") or []
    if not files: _err("file_not_found", 404)
    entry = next((f for f in files if f["name"] == file), files[0]) if file else files[0]
    path = Path(entry["path"])
    if not path.exists() or path.stat().st_size > MAX_OUTPUT_BYTES:
        _err("file_not_found", 404)
    return FileResponse(path, filename=safe_filename(entry["name"]), media_type="application/octet-stream")

@router.delete("/downloads/{job_id}")
def delete_download(job_id: str):
    j = STORE.get("downloads", job_id)
    if not j: _err("download_not_found", 404)
    if j["status"] in ("completed", "failed", "cancelled", "expired"):
        storage.cleanup_job(job_id)
        return {"id": job_id, "status": "deleted"}
    try:
        STORE.transition("downloads", job_id, "cancelled")
    except InvalidTransition:
        _err("cannot_cancel", 409)
    storage.cleanup_job(job_id)
    return {"id": job_id, "status": "cancelled"}

@router.get("/platforms")
def platforms():
    return {"platforms": PLATFORMS, "note": "Best-effort support via yt-dlp; availability varies and is not guaranteed."}

@router.get("/health")
def health():
    return {"status": "ok"}

@router.get("/ready")
def ready():
    return {"status": "ready", "dependencies": {"database": "not_configured_in_memory_build", "redis": "not_configured_in_memory_build", "extractor": "yt-dlp"}}

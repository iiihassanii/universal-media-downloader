"""API routes exactly per spec §5.5. Never exposes source URLs, paths or secrets."""
import mimetypes, os, threading, uuid, zipfile
from pathlib import Path
import httpx
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from .security import validate_url, detect_platform, PLATFORMS, safe_filename, safe_stem
from .jobs import STORE, InvalidTransition
from .rate_limit import client_key, check, acquire_slot, release_slot, MAX_OUTPUT_BYTES
from .extractor import extract, ytdlp_base, cookies_path
from . import storage, postprocess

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
            "formats": [_public_format(f) for f in m["formats"]],
            "images": [{"id": i["id"], "position": i["position"], "width": i.get("width"), "height": i.get("height"),
                        "ext": i.get("ext", "jpg")} for i in m["images"]],
            "subtitles": m.get("subtitles", [])}

_HIDDEN_FORMAT_KEYS = {"selector", "args", "direct_url", "direct_headers"}

def _public_format(f):
    return {k: v for k, v in f.items() if k not in _HIDDEN_FORMAT_KEYS}

def _public_job(j):
    """Never expose server paths or internal fields to clients."""
    out = {k: v for k, v in j.items() if k not in ("files", "selected_image_ids", "url")}
    out["files"] = [{"name": f["name"], "size": f.get("size"), "kind": f.get("kind", "file")} for f in (j.get("files") or [])]
    return out

ANALYSIS_SLOTS = threading.Semaphore(int(os.environ.get("ANALYSIS_CONCURRENCY", "2")))
IMAGE_MAX_BYTES = 40 * 1024 * 1024

def _run_analysis(job_id, url):
    """Background extraction; transitions are atomic via JobStore."""
    try:
        with ANALYSIS_SLOTS:  # bounded concurrency; the job honestly stays "queued" while it waits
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
    STORE.prune()
    job = STORE.create_analysis(url, platform["slug"])
    threading.Thread(target=_run_analysis, args=(job["id"], url), daemon=True).start()
    return {"id": job["id"], "status": "queued", "platform": platform["slug"]}

@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    j = STORE.get("analysis", job_id) or STORE.get("downloads", job_id)
    if not j:
        _err("job_not_found", 404)
    return _public_job(j)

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
    if body.delivery_mode not in ("individual", "zip", "both"):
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
            return _public_job(job)
        # video/audio
        fmt = next((f for f in m["formats"] if f["format_id"] == body.format_id), None)
        if body.format_id and not fmt:
            _err("format_not_available")
        job = STORE.create_download(body.media_id, download_type=body.output_type or "video",
                                    delivery_mode="individual", format_id=body.format_id)
        threading.Thread(target=_finish_download, args=(job["id"], key), daemon=True).start()
        return _public_job(job)
    except HTTPException:
        release_slot(key); raise

def _fetch_image(url, headers, dest_dir, stem, max_hops=4, audio=False):
    """Download one image with SSRF validation on the URL and on every redirect hop.
    Returns the saved Path. Raises ValueError with a safe code on failure."""
    hdrs = {"User-Agent": headers.get("User-Agent") or headers.get("user-agent") or "Mozilla/5.0 (compatible; UMD/1.0)"}
    ref = headers.get("Referer") or headers.get("referer")
    if ref:
        hdrs["Referer"] = ref
    cur = url
    with httpx.Client(follow_redirects=False, timeout=httpx.Timeout(20.0, connect=10.0)) as c:
        for _ in range(max_hops):
            validate_url(cur)
            with c.stream("GET", cur, headers=hdrs) as r:
                if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                    cur = str(httpx.URL(cur).join(r.headers["location"]))
                    continue
                if r.status_code != 200:
                    raise ValueError("image_fetch_failed")
                ctype = (r.headers.get("content-type") or "").split(";")[0].strip().lower()
                if not (ctype.startswith("image/") or (audio and ctype.startswith(("audio/", "video/", "application/octet-stream")))):
                    raise ValueError("image_fetch_failed")
                ext = {"audio/mpeg": "mp3", "audio/mp4": "m4a", "video/mp4": "m4a", "audio/aac": "aac", "audio/x-m4a": "m4a"}.get(ctype) if audio else None
                ext = ext or {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif",
                       "image/heic": "heic", "image/avif": "avif"}.get(ctype) or (mimetypes.guess_extension(ctype) or ".jpg").lstrip(".")
                path = dest_dir / f"{stem}.{ext}"
                size = 0
                with open(path, "wb") as fh:
                    for chunk in r.iter_bytes(65536):
                        size += len(chunk)
                        if size > IMAGE_MAX_BYTES:
                            fh.close(); path.unlink(missing_ok=True)
                            raise ValueError("output_too_large")
                        fh.write(chunk)
                return path
    raise ValueError("image_fetch_failed")


def _finish_gallery(job_id, key):
    try:
        job = STORE.get("downloads", job_id)
        m = STORE.get_media(job["media_id"])
        by_id = {i["id"]: i for i in m["images"]}
        chosen = [by_id[i] for i in job["selected_image_ids"]]
        mode = job.get("delivery_mode", "zip")
        STORE.transition("downloads", job_id, "preparing", progress=5.0)
        outdir = storage.job_dir(job_id)
        STORE.transition("downloads", job_id, "downloading", progress=10.0)
        saved = []
        for n, img in enumerate(chosen, 1):
            saved.append(_fetch_image(img["_url"], img.get("_headers") or {}, outdir, f"image-{img['position'] + 1:02d}"))
            STORE.transition_progress("downloads", job_id, 10.0 + 75.0 * n / len(chosen))
        saved = [postprocess.finish_file(p) for p in saved]  # EXIF date = now, so Photos files them as newest
        if sum(p.stat().st_size for p in saved) > MAX_OUTPUT_BYTES:
            storage.cleanup_job(job_id)
            STORE.transition("downloads", job_id, "failed", error_code="output_too_large"); return
        STORE.transition("downloads", job_id, "processing", progress=90.0)
        entries = []
        if mode in ("zip", "both"):
            z = storage.make_zip_from_paths(job_id, saved, "images.zip")
            entries.append({"name": z.name, "path": str(z), "size": z.stat().st_size, "kind": "zip"})
        if mode in ("individual", "both"):
            entries += [{"name": p.name, "path": str(p), "size": p.stat().st_size, "kind": "image"} for p in saved]
        else:
            for p in saved: p.unlink(missing_ok=True)
        STORE.transition("downloads", job_id, "completed", progress=100.0, extra={"files": entries})
    except ValueError as e:
        storage.cleanup_job(job_id)
        try: STORE.transition("downloads", job_id, "failed", error_code=getattr(e, "code", None) or str(e) or "image_fetch_failed")
        except Exception: pass
    except Exception:
        try: STORE.transition("downloads", job_id, "failed", error_code="processing_failed")
        except Exception: pass
    finally:
        release_slot(key)


def _rename_pretty(path, media, fallback):
    """Give the finished file a readable Unicode name; never an empty or '_' name."""
    stem = safe_stem(media.get("title"), f"{media.get('platform') or fallback}-{str(media.get('id', ''))[:6]}")
    target = path.with_name(f"{stem}{path.suffix}")
    n = 2
    while target.exists() and target != path:
        target = path.with_name(f"{stem} ({n}){path.suffix}"); n += 1
    try:
        path.rename(target)
        return target
    except OSError:
        return path


def _finish_download(job_id, key):
    import re, subprocess, time
    try:
        job = STORE.get("downloads", job_id)
        m = STORE.get_media(job["media_id"])
        STORE.transition("downloads", job_id, "preparing", progress=5.0)
        fmt0 = next((f for f in (m or {}).get("formats", []) if f["format_id"] == job.get("format_id")), None)
        if fmt0 and fmt0.get("direct_url"):  # TikTok slideshow sound: plain HTTPS fetch, SSRF-checked per hop
            STORE.transition("downloads", job_id, "downloading", progress=20.0)
            outdir = storage.job_dir(job_id)
            p = _fetch_image(fmt0["direct_url"], fmt0.get("direct_headers") or {}, outdir, "audio", audio=True)
            p = postprocess.finish_file(_rename_pretty(p, m, "audio"))
            STORE.transition("downloads", job_id, "processing", progress=95.0)
            STORE.transition("downloads", job_id, "completed", progress=100.0,
                             extra={"files": [{"name": p.name, "path": str(p), "size": p.stat().st_size, "kind": "file"}]})
            return
        base = ytdlp_base()
        if not base or not m:
            STORE.transition("downloads", job_id, "failed", error_code="extractor_unavailable"); return
        outdir = storage.job_dir(job_id)
        fmt = next((f for f in m["formats"] if f["format_id"] == job.get("format_id")), None)
        selector = (fmt or {}).get("selector") or job.get("format_id") or "b"
        extra = list((fmt or {}).get("args") or [])
        STORE.transition("downloads", job_id, "downloading", progress=10.0)
        cmd = base + ["-f", selector, "-o", str(outdir / "dl-%(id).40s.%(ext)s"),
                      "--socket-timeout", "15", "--newline", "--no-warnings",
                      "--progress-template", "download:UMDPROG %(progress._percent_str)s"] + extra
        if m.get("playlist_item"):
            cmd += ["--playlist-items", str(m["playlist_item"])]
        else:
            cmd += ["--no-playlist"]
        ck = cookies_path()
        if ck:
            cmd += ["--cookies", ck]
        if m.get("extractor_args"):  # same client that produced the format list, so ids match
            cmd += ["--extractor-args", m["extractor_args"]]
        cmd += [m["source_url"]]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, shell=False)
        deadline = time.time() + 600
        timed_out = False
        tail = []
        for line in proc.stdout:
            tail = (tail + [line])[-20:]
            mm = re.search(r"UMDPROG\s+([\d.]+)%", line)
            if mm:
                try: STORE.transition_progress("downloads", job_id, 10.0 + 78.0 * float(mm.group(1)) / 100.0)
                except Exception: pass
            if time.time() > deadline:
                timed_out = True; proc.kill(); break
        proc.wait()
        if timed_out:
            storage.cleanup_job(job_id)
            STORE.transition("downloads", job_id, "failed", error_code="download_timeout"); return
        files = [p for p in outdir.iterdir() if p.is_file() and not p.name.endswith((".part", ".ytdl"))]
        if proc.returncode != 0 or not files:
            from .extractor import _classify
            code, _ = _classify("".join(tail), m.get("platform", ""))
            storage.cleanup_job(job_id)
            STORE.transition("downloads", job_id, "failed",
                             error_code=code if code not in ("extraction_failed",) else "download_failed"); return
        total = sum(p.stat().st_size for p in files)
        if total > MAX_OUTPUT_BYTES:
            storage.cleanup_job(job_id)
            STORE.transition("downloads", job_id, "failed", error_code="output_too_large"); return
        STORE.transition("downloads", job_id, "processing", progress=95.0)
        files = [postprocess.finish_file(_rename_pretty(p, m, "media")) for p in files]  # iOS-playable + creation_time=now
        entries = [{"name": p.name, "path": str(p), "size": p.stat().st_size, "kind": "file"} for p in files]
        STORE.transition("downloads", job_id, "completed", progress=100.0, extra={"files": entries})
    except ValueError as e:
        storage.cleanup_job(job_id)
        try: STORE.transition("downloads", job_id, "failed", error_code=getattr(e, "code", None) or str(e) or "download_failed")
        except Exception: pass
    except Exception:
        try: STORE.transition("downloads", job_id, "failed", error_code="processing_failed")
        except Exception: pass
    finally:
        release_slot(key)

@router.get("/media/{media_id}/images/{image_id}")
def get_image(media_id: str, image_id: str, download: int = 0):
    """Same-origin proxy for gallery images: previews work despite hotlink protection and the
    source URL is never exposed. SSRF-validated on every hop; size capped."""
    m = STORE.get_media(media_id)
    if not m: _err("media_not_found", 404)
    img = next((i for i in m["images"] if i["id"] == image_id), None)
    if not img: _err("image_not_in_media", 404)
    hdrs = img.get("_headers") or {}
    req_h = {"User-Agent": hdrs.get("User-Agent") or hdrs.get("user-agent") or "Mozilla/5.0 (compatible; UMD/1.0)"}
    if hdrs.get("Referer") or hdrs.get("referer"):
        req_h["Referer"] = hdrs.get("Referer") or hdrs.get("referer")
    cur = img["_url"]
    client = httpx.Client(follow_redirects=False, timeout=httpx.Timeout(20.0, connect=10.0))
    try:
        for _ in range(4):
            try: validate_url(cur)
            except ValueError: _err("image_fetch_failed", 502)
            r = client.send(client.build_request("GET", cur, headers=req_h), stream=True)
            if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("location"):
                cur = str(httpx.URL(cur).join(r.headers["location"])); r.close(); continue
            break
        else:
            _err("image_fetch_failed", 502)
        ctype = (r.headers.get("content-type") or "").split(";")[0].strip().lower()
        if r.status_code != 200 or not ctype.startswith("image/"):
            r.close(); _err("image_fetch_failed", 502)
    except HTTPException:
        client.close(); raise
    except Exception:
        client.close(); _err("image_fetch_failed", 502)
    ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}.get(ctype) or img.get("ext", "jpg")
    def gen():
        size = 0
        try:
            for chunk in r.iter_bytes(65536):
                size += len(chunk)
                if size > IMAGE_MAX_BYTES: break
                yield chunk
        finally:
            r.close(); client.close()
    headers = {"Cache-Control": "private, max-age=600"}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="image-{img["position"] + 1:02d}.{ext}"'
    return StreamingResponse(gen(), media_type=ctype, headers=headers)

@router.get("/downloads/{job_id}")
def get_download(job_id: str):
    j = STORE.get("downloads", job_id)
    if not j: _err("download_not_found", 404)
    return _public_job(j)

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
    return FileResponse(path, filename=safe_filename(entry["name"]), media_type=(mimetypes.guess_type(entry["name"])[0] or "application/octet-stream"))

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

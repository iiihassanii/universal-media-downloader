"""Finish downloaded files so an iPhone can play them and Photos files them under today.

Two honest jobs, lossless unless conversion is unavoidable:

1. iOS playback. An MP4 whose video track is VP9/AV1, or whose audio track is Opus, shows
   a crossed-out play button on iPhone and Photos will not take it. Format selection already
   prefers H.264/AAC; when the source simply has no such stream at that quality, convert the
   file to H.264/AAC here. Otherwise remux with -c copy (no quality loss) and +faststart so
   playback starts immediately.

2. Photos ordering. iOS Photos sorts items by the file's embedded creation date, not the day
   it was saved, so a video carrying its original upload date sinks into old years. Every
   MP4/M4A/MOV handed out gets creation_time = now (overwriting any old stamp), MP3 gets a
   current date tag, and JPEG/WebP images get EXIF DateTimeOriginal/DateTimeDigitized = now.
   Pixels and audio samples are never recompressed for stamping. PNG/GIF carry no standard
   date field Photos reads; they are left untouched and Photos files those by save date.

Any ffmpeg/piexif failure keeps the original bytes: a correct file beats no file.
"""
import json, shutil, subprocess
from datetime import datetime, timezone
from pathlib import Path

IOS_VIDEO_CODECS = {"h264", "hevc", "mpeg4", "mjpeg", "mpeg2video"}
IOS_AUDIO_CODECS = {"aac", "mp3", "alac", "pcm_s16le"}
MP4_FAMILY = {".mp4", ".m4v", ".mov", ".m4a"}
IMAGE_EXTS = {".jpg", ".jpeg", ".webp"}
REMUX_TIMEOUT = 180
TRANSCODE_TIMEOUT = 540
# Above this size a transcode would take too long on a small host; keep the original file.
TRANSCODE_MAX_BYTES = 400 * 1024 * 1024


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _run(cmd, timeout):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=False)
    except subprocess.TimeoutExpired:
        return None


def _codecs(path: Path):
    """(video_codec, audio_codec) lowercased, None when absent; None on probe failure.
    Attached pictures (cover art) are not the video track."""
    exe = shutil.which("ffprobe")
    if not exe:
        return None
    p = _run([exe, "-v", "error", "-print_format", "json", "-show_streams", str(path)], 60)
    if not p or p.returncode != 0:
        return None
    try:
        streams = json.loads(p.stdout or "{}").get("streams") or []
    except Exception:
        return None
    v = next((str(s.get("codec_name") or "").lower() for s in streams
              if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    a = next((str(s.get("codec_name") or "").lower() for s in streams if s.get("codec_type") == "audio"), None)
    return v, a


def _finish_mp4_family(path: Path) -> Path:
    """Remux (or, only when iOS cannot play the streams, transcode) an mp4-family file and
    stamp creation_time=now. Returns the path to keep (original on any failure)."""
    ff = shutil.which("ffmpeg")
    if not ff or not path.exists():
        return path
    probed = _codecs(path)
    v, a = probed if probed else (None, None)
    needs_video = bool(v) and v not in IOS_VIDEO_CODECS
    needs_audio = bool(a) and a not in IOS_AUDIO_CODECS
    tmp = path.with_name(f"{path.stem}.umdfix{path.suffix}")
    base = [ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(path)]
    tail = ["-movflags", "+faststart", "-metadata", f"creation_time={_now_iso()}"]
    if needs_video and path.stat().st_size <= TRANSCODE_MAX_BYTES:
        # No iOS-playable stream existed at the source: convert honestly to H.264/AAC.
        cmd = base + ["-map", "0", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                      "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k"] + tail + [str(tmp)]
        timeout = TRANSCODE_TIMEOUT
    elif needs_audio:
        cmd = base + ["-map", "0", "-c", "copy", "-c:a", "aac", "-b:a", "160k"] + tail + [str(tmp)]
        timeout = TRANSCODE_TIMEOUT
    else:
        cmd = base + ["-map", "0", "-c", "copy"] + tail + [str(tmp)]
        timeout = REMUX_TIMEOUT
    p = _run(cmd, timeout)
    if p and p.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
        tmp.replace(path)
    else:
        tmp.unlink(missing_ok=True)  # keep the original file untouched
    return path


def _finish_mp3(path: Path) -> Path:
    ff = shutil.which("ffmpeg")
    if not ff or not path.exists():
        return path
    tmp = path.with_name(f"{path.stem}.umdfix{path.suffix}")
    p = _run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
              "-c", "copy", "-id3v2_version", "3",
              "-metadata", f"date={datetime.now(timezone.utc).year}", str(tmp)], REMUX_TIMEOUT)
    if p and p.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
        tmp.replace(path)
    else:
        tmp.unlink(missing_ok=True)
    return path


def _finish_image(path: Path) -> Path:
    """EXIF DateTimeOriginal/DateTimeDigitized = now for JPEG/WebP without recompressing pixels."""
    if path.suffix.lower() not in IMAGE_EXTS or not path.exists():
        return path
    try:
        import piexif
    except ImportError:
        return path
    try:
        now = datetime.now().strftime("%Y:%m:%d %H:%M:%S").encode()
        try:
            exif = piexif.load(str(path))
        except Exception:
            exif = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
        exif.setdefault("Exif", {})[piexif.ExifIFD.DateTimeOriginal] = now
        exif["Exif"][piexif.ExifIFD.DateTimeDigitized] = now
        exif.setdefault("0th", {})[piexif.ImageIFD.DateTime] = now
        piexif.insert(piexif.dump(exif), str(path))
    except Exception:
        pass  # original bytes stay as they were
    return path


def finish_file(path) -> Path:
    """Post-process one finished output file in place; returns the path to publish."""
    path = Path(path)
    ext = path.suffix.lower()
    try:
        if ext in MP4_FAMILY:
            return _finish_mp4_family(path)
        if ext == ".mp3":
            return _finish_mp3(path)
        return _finish_image(path)
    except Exception:
        return path

"""Post-processing: iOS-playable output and Photos-friendly creation dates."""
import json, shutil, subprocess
from pathlib import Path
import pytest
from app import postprocess

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
                                reason="ffmpeg/ffprobe not installed")


def _probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                       capture_output=True, text=True)
    return json.loads(p.stdout)


def _make_mp4(path: Path, vcodec="libx264", creation="2005-04-23T00:00:00Z"):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=duration=1:size=160x120:rate=5",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
                    "-c:v", vcodec, "-c:a", "aac", "-metadata", f"creation_time={creation}", str(path)], check=True)


def test_remux_stamps_creation_time_now(tmp_path):
    f = tmp_path / "clip.mp4"
    _make_mp4(f)
    out = postprocess.finish_file(f)
    info = _probe(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert v["codec_name"] == "h264"  # stream copied, not re-encoded
    ctime = info["format"]["tags"].get("creation_time", "")
    assert not ctime.startswith("2005")  # old stamp replaced with now


def test_vp9_in_mp4_is_transcoded_for_ios(tmp_path):
    f = tmp_path / "clip.mp4"
    _make_mp4(f, vcodec="libvpx-vp9")
    out = postprocess.finish_file(f)
    info = _probe(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert v["codec_name"] == "h264"  # iOS cannot play VP9; converted honestly


def test_jpeg_gets_exif_date(tmp_path):
    piexif = pytest.importorskip("piexif")
    f = tmp_path / "img.jpg"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=duration=1:size=64x64:rate=1", "-frames:v", "1", str(f)], check=True)
    before = f.read_bytes()
    postprocess.finish_file(f)
    exif = piexif.load(str(f))
    assert piexif.ExifIFD.DateTimeOriginal in exif.get("Exif", {})
    assert f.read_bytes() != before and f.read_bytes().startswith(b"\xff\xd8")  # still a valid JPEG

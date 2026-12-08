import http.server, threading, time
import pytest
from fastapi.testclient import TestClient
from app.extractor import _normalize, build_formats, _classify
from app.main import app
from app import api as api_mod
from app.jobs import STORE

PLATFORM = {"name": "Instagram", "slug": "instagram"}

def test_instagram_carousel_images_become_gallery():
    info = {"_type": "playlist", "title": "Post by x", "http_headers": {"Referer": "https://www.instagram.com/"},
            "entries": [
                {"id": "1", "formats": [], "thumbnails": [{"url": "https://cdn.example/a_small.jpg", "width": 320, "height": 320},
                                                        {"url": "https://cdn.example/a_big.jpg", "width": 1080, "height": 1080}]},
                {"id": "2", "formats": [], "thumbnails": [{"url": "https://cdn.example/b.webp", "width": 1080, "height": 1350}]},
            ]}
    m = _normalize(info, "https://www.instagram.com/p/x/", PLATFORM)
    assert m["type"] == "gallery" and len(m["images"]) == 2 and m["formats"] == []
    assert m["images"][0]["_url"].endswith("a_big.jpg") and m["images"][1]["ext"] == "webp"
    assert m["images"][0]["_headers"]["Referer"].startswith("https://www.instagram.com")

def test_single_image_post_without_formats():
    info = {"id": "1", "title": "Photo", "formats": [], "thumbnails": [{"url": "https://cdn.example/p.jpg", "width": 1080, "height": 1080}]}
    m = _normalize(info, "https://www.instagram.com/p/x/", PLATFORM)
    assert m["type"] == "image" and len(m["images"]) == 1

def test_mixed_carousel_offers_video_formats_and_images():
    info = {"_type": "playlist", "entries": [
        {"formats": [], "thumbnails": [{"url": "https://cdn.example/a.jpg", "width": 10, "height": 10}]},
        {"formats": [{"format_id": "v1", "ext": "mp4", "vcodec": "avc1", "acodec": "mp4a", "height": 720, "url": "https://cdn.example/v.mp4"}]}]}
    m = _normalize(info, "https://www.instagram.com/p/x/", PLATFORM)
    assert m["type"] == "gallery" and len(m["images"]) == 1 and m["playlist_item"] == 2
    assert any(f["kind"] == "video_audio" for f in m["formats"])

def test_formats_labelled_and_drm_skipped():
    raw = [
        {"format_id": "sb0", "ext": "mhtml", "vcodec": "none", "acodec": "none", "height": 90, "format_note": "storyboard"},
        {"format_id": "137", "ext": "mp4", "vcodec": "avc1", "acodec": "none", "height": 1080, "tbr": 4000, "filesize": 100},
        {"format_id": "136", "ext": "mp4", "vcodec": "avc1", "acodec": "none", "height": 720, "tbr": 2000},
        {"format_id": "140", "ext": "m4a", "vcodec": "none", "acodec": "mp4a", "abr": 128, "filesize": 10},
        {"format_id": "251", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 130},
        {"format_id": "drm1", "ext": "mp4", "vcodec": "avc1", "acodec": "mp4a", "height": 2160, "has_drm": True},
    ]
    f = build_formats(raw)
    ids = {x["format_id"]: x for x in f}
    assert "sb0" not in ids and "drm1" not in ids and "m-2160" not in ids
    assert ids["m-1080"]["kind"] == "video_audio" and ids["m-1080"]["filesize"] >= 100
    assert ids["137"]["kind"] == "video_only" and ids["137"]["has_audio"] is False
    assert ids["audio-mp3"]["kind"] == "audio" and ids["140"]["kind"] == "audio"

def test_instagram_errors_are_login_required():
    code, _ = _classify("ERROR: [Instagram] X: Instagram sent an empty media response. Check if this post is accessible ... --cookies", "instagram")
    assert code == "instagram_login_required"

class _H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/redir":
            self.send_response(302); self.send_header("Location", "/a.jpg"); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "image/jpeg"); self.end_headers(); self.wfile.write(b"\xff\xd8JPEGDATA" + self.path.encode())
    def log_message(self, *a): pass

def test_gallery_download_zip_and_individual_and_no_path_leak(monkeypatch):
    srv = http.server.HTTPServer(("127.0.0.1", 0), _H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(api_mod, "validate_url", lambda u: u)  # local test server only
    STORE.put_media({"id": "m-g2", "platform": "instagram", "platform_name": "Instagram", "title": "t", "type": "gallery",
                     "formats": [], "subtitles": [], "source_url": "https://www.instagram.com/p/x/",
                     "images": [{"id": "img-1", "position": 0, "ext": "jpg", "_url": f"http://127.0.0.1:{port}/redir", "_headers": {}},
                                {"id": "img-2", "position": 1, "ext": "jpg", "_url": f"http://127.0.0.1:{port}/b.jpg", "_headers": {}}]})
    c = TestClient(app, headers={"x-forwarded-for": "9.9.9.9"})
    r = c.post("/api/v1/downloads", json={"media_id": "m-g2", "download_type": "images", "selected_image_ids": ["img-1", "img-2"], "delivery_mode": "both"})
    assert r.status_code == 202, r.text
    jid = r.json()["id"]
    for _ in range(50):
        j = c.get(f"/api/v1/downloads/{jid}").json()
        if j["status"] in ("completed", "failed"): break
        time.sleep(0.1)
    assert j["status"] == "completed", j
    assert {f["kind"] for f in j["files"]} == {"zip", "image"} and all("path" not in f for f in j["files"])
    z = c.get(f"/api/v1/downloads/{jid}/file?file=images.zip")
    assert z.status_code == 200 and z.content[:2] == b"PK"
    one = c.get(f"/api/v1/downloads/{jid}/file?file=image-02.jpg")
    assert one.content.startswith(b"\xff\xd8JPEG")
    p = c.get("/api/v1/media/m-g2/images/img-1?download=1")
    assert p.status_code == 200 and "attachment" in p.headers["content-disposition"]
    pub = c.get("/api/v1/media/m-g2").json()
    assert all("_url" not in i and "url" not in i for i in pub["images"])
    srv.shutdown()

def test_merged_selector_prefers_ios_playable_streams():
    raw = [
        {"format_id": "v-av1", "ext": "mp4", "vcodec": "av01.0", "acodec": "none", "height": 1080, "tbr": 5000},
        {"format_id": "v-h264", "ext": "mp4", "vcodec": "avc1.640028", "acodec": "none", "height": 1080, "tbr": 4000},
        {"format_id": "a-opus", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 130},
        {"format_id": "a-aac", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128},
    ]
    ids = {x["format_id"]: x for x in build_formats(raw)}
    sel = ids["m-1080"]["selector"]
    # H.264 + AAC combinations are tried before any VP9/AV1/Opus pair.
    assert "bv*[height<=1080][vcodec^=avc1]+ba[acodec^=mp4a]" in sel
    assert sel.index("[vcodec^=avc1]") < sel.rindex("bv*[height<=1080]+ba")
    assert ids["m-1080"]["codec"] == "h264"  # an iPhone-ready stream exists at this height

def test_merged_codec_hint_is_honest_without_h264():
    raw = [
        {"format_id": "v-av1", "ext": "mp4", "vcodec": "av01.0.08M", "acodec": "none", "height": 1080, "tbr": 5000},
        {"format_id": "a-opus", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 130},
    ]
    ids = {x["format_id"]: x for x in build_formats(raw)}
    assert ids["m-1080"]["codec"].startswith("av01")  # frontend warns: needs conversion for iPhone

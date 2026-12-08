import json
from app import tiktok
from app.extractor import _tiktok_photo_media
from app.security import safe_stem, safe_filename

def test_unicode_names_kept_and_never_underscore_only():
    assert safe_stem("انتصار جديد 🏆🔥 للمجد") == "انتصار جديد للمجد"
    assert safe_stem("Café déjà vu: ✨") == "Café déjà vu"
    assert safe_stem("🏆🔥🏆", "tiktok-ab12cd") == "tiktok-ab12cd"
    assert safe_stem("../../etc/passwd") == "etc passwd"
    assert safe_filename("🔥.mp4") == "file.mp4"
    assert safe_filename("فيديو.mp4") == "فيديو.mp4"

def _page(item):
    data = {"__DEFAULT_SCOPE__": {"webapp.reflow.video.detail": {"itemInfo": {"itemStruct": item}}}}
    return f'<html><script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">{json.dumps(data)}</script></html>'

ITEM = {"desc": "سلايدات", "author": {"uniqueId": "u"}, "music": {"playUrl": "https://v.tiktokcdn.com/a", "duration": 15, "title": "s"},
        "imagePost": {"images": [{"imageURL": {"urlList": ["https://p.tiktokcdn.com/1.jpeg"], "imageWidth": 10, "imageHeight": 20}},
                                 {"imageURL": {"urlList": ["https://p.tiktokcdn.com/2.jpeg"]}}], "cover": {"urlList": []}}}

def test_parse_item_and_media(monkeypatch):
    assert tiktok._parse_item(_page(ITEM))["desc"] == "سلايدات"
    assert tiktok._parse_item("<html>captcha</html>") is None
    monkeypatch.setattr(tiktok, "fetch_photo_post", lambda u: (True, {"title": "t", "description": "d", "images": [
        {"url": "https://p.tiktokcdn.com/1.jpeg", "width": 1, "height": 1}, {"url": "https://p.tiktokcdn.com/2.jpeg", "width": 1, "height": 1}],
        "audio_url": "https://v.tiktokcdn.com/a", "duration": 15, "thumbnail": None}))
    ok, m = _tiktok_photo_media("https://www.tiktok.com/@u/photo/1", {"name": "TikTok"})
    assert ok and m["type"] == "gallery" and len(m["images"]) == 2 and m["formats"][0]["kind"] == "audio"

def test_is_photo_url():
    assert tiktok.is_photo_url("https://www.tiktok.com/@u/photo/123?x=1")
    assert not tiktok.is_photo_url("https://www.tiktok.com/@u/video/123")

def test_direct_audio_download_completes(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app.main import app
    from app import api as api_mod, storage
    from app.jobs import STORE
    import time
    media = {"id": "m-tt", "platform": "tiktok", "platform_name": "TikTok", "title": "انتصار 🏆", "description": "", "thumbnail": None,
             "duration": 15, "type": "gallery", "images": [],
             "formats": [{"format_id": "tt-audio", "type": "audio", "kind": "audio", "container": "m4a", "direct_url": "https://v.tiktokcdn.com/a", "direct_headers": {}}]}
    STORE.put_media(media)
    def fake_fetch(url, headers, dest, stem, max_hops=4, audio=False):
        p = dest / f"{stem}.m4a"; p.write_bytes(b"x" * 10); return p
    monkeypatch.setattr(api_mod, "_fetch_image", fake_fetch)
    c = TestClient(app)
    j = c.post("/api/v1/downloads", json={"media_id": "m-tt", "format_id": "tt-audio", "output_type": "audio"}).json()
    for _ in range(40):
        s = c.get(f"/api/v1/downloads/{j['id']}").json()
        if s["status"] in ("completed", "failed"): break
        time.sleep(0.1)
    assert s["status"] == "completed" and s["files"][0]["name"] == "انتصار.m4a"

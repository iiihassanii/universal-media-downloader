from fastapi.testclient import TestClient
from app.main import app
from app.jobs import STORE

client = TestClient(app)

def test_health_ready_platforms():
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    assert client.get("/api/v1/ready").status_code == 200
    assert any(p["slug"] == "youtube" for p in client.get("/api/v1/platforms").json()["platforms"])

def test_analyze_rejects_ssrf_and_invalid():
    assert client.post("/api/v1/analyze", json={"url": "http://127.0.0.1/"}).status_code in (400, 422)
    assert client.post("/api/v1/analyze", json={"url": "not a url"}).status_code in (400, 422)
    assert client.post("/api/v1/analyze", json={"url": "https://unknown-site-xyz.example/v/1"}).status_code == 422

def test_gallery_ownership_validation():
    media = {"id": "m-gallery", "platform": "instagram", "platform_name": "Instagram",
             "title": "t", "description": "", "thumbnail": None, "duration": None, "type": "image",
             "formats": [], "images": [{"id": "img-1", "url": "https://example.com/1.jpg", "position": 0},
                                       {"id": "img-2", "url": "https://example.com/2.jpg", "position": 1}],
             "subtitles": []}
    STORE.put_media(media)
    # foreign image id must be rejected
    r = client.post("/api/v1/downloads", json={"media_id": "m-gallery", "download_type": "images",
                                               "selected_image_ids": ["img-1", "img-OTHER"], "delivery_mode": "individual"})
    assert r.status_code == 400 and r.json()["detail"]["error_code"] == "image_not_in_media"
    # empty selection rejected
    r = client.post("/api/v1/downloads", json={"media_id": "m-gallery", "download_type": "images",
                                               "selected_image_ids": [], "delivery_mode": "zip"})
    assert r.status_code == 400
    # unknown media
    assert client.post("/api/v1/downloads", json={"media_id": "nope", "download_type": "images",
                                                  "selected_image_ids": ["img-1"]}).status_code == 404

def test_zip_preserves_bytes():
    from app.storage import make_zip
    import zipfile
    data = b"\x89PNG\r\n\x1a\nFAKE-IMAGE-BYTES"
    p = make_zip("test-zip-job", [("photo.png", data), ("photo.png", data)])
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        assert len(names) == 2 and names[0] != names[1]  # collision suffix
        assert z.read(names[0]) == data and z.read(names[1]) == data

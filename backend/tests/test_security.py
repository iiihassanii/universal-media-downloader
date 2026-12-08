import pytest
from app.security import validate_url, SSRFError

def test_rejects_non_http():
    with pytest.raises(ValueError): validate_url("ftp://example.com/x")
    with pytest.raises(ValueError): validate_url("file:///etc/passwd")
    with pytest.raises(ValueError): validate_url("")

def test_rejects_localhost_and_private():
    for u in ["http://localhost/admin", "http://127.0.0.1/", "http://10.0.0.5/",
              "http://192.168.1.1/", "http://169.254.169.254/latest/meta-data/",
              "http://[::1]/", "http://172.16.0.1/"]:
        with pytest.raises(ValueError): validate_url(u)

def test_accepts_public_url():
    assert validate_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ").startswith("https://")

def test_rejects_unresolvable(monkeypatch):
    import socket
    from app import security
    def boom(*a, **k): raise socket.gaierror("no such host")
    monkeypatch.setattr(security.socket, "getaddrinfo", boom)
    with pytest.raises(ValueError): validate_url("https://nonexistent.invalid.example/")

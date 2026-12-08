import pytest
from app.jobs import JobStore, InvalidTransition

def test_analysis_transitions():
    s = JobStore()
    j = s.create_analysis("https://example.com/x", "youtube")
    assert s.transition("analysis", j["id"], "running")["status"] == "running"
    assert s.transition("analysis", j["id"], "completed")["status"] == "completed"
    with pytest.raises(InvalidTransition):
        s.transition("analysis", j["id"], "running")

def test_download_transitions_and_invalid():
    s = JobStore()
    j = s.create_download("m1", download_type="video")
    s.transition("downloads", j["id"], "preparing")
    s.transition("downloads", j["id"], "downloading")
    with pytest.raises(InvalidTransition):
        s.transition("downloads", j["id"], "queued")
    s.transition("downloads", j["id"], "processing")
    s.transition("downloads", j["id"], "completed")
    with pytest.raises(InvalidTransition):
        s.transition("downloads", j["id"], "cancelled")

def test_unknown_job():
    s = JobStore()
    with pytest.raises(KeyError): s.transition("analysis", "nope", "running")

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
BASE = {"device_id": "test-dev", "today": "2026-11-29", "text": "", "source": "typed"}


def turn(**kw):
    r = client.post("/api/turn", json={**BASE, **kw})
    assert r.status_code == 200
    return r.json()


def test_health():
    assert client.get("/api/health").json() == {"ok": True, "sarvam": False}


def test_log_confirm_cancel():
    r = turn(text="aaj Raju ke saath kaam kiya")
    assert r["state"] == "confirm" and r["draft"]["rate"] == 800
    assert r["summary"]["balance"] == 600
    assert turn(action="confirm")["state"] == "saved"
    assert turn(action="cancel")["state"] == "idle"


def test_two_failures_open_form():
    first = turn(device_id="fail-dev", action="fail")
    assert first["state"] == "error" and first["show_form"] is False
    assert turn(device_id="fail-dev", action="fail")["show_form"] is True

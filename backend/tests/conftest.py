import pytest
from fastapi.testclient import TestClient

from app import dialog, ledger
from app.main import app

TODAY = "2026-11-29"


@pytest.fixture()
def api():
    """Fresh in-memory database and sessions; returns a say(dev, text, **kw) helper."""
    ledger.connect(":memory:")
    dialog.reset()
    with TestClient(app) as c:
        ledger.connect(":memory:")

        def say(dev, text="", **kw):
            r = c.post("/api/turn", json={"device_id": dev, "today": TODAY, "text": text, **kw})
            assert r.status_code == 200
            return r.json()
        say.client = c
        yield say

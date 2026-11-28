"""FastAPI app: the API in docs/CONTRACT.md plus the static frontend, on one port."""
import datetime as dt
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import dialog, ledger
from .text import name_key

@asynccontextmanager
async def lifespan(_app):
    ledger.connect()
    yield


app = FastAPI(title="Mera Hisaab", lifespan=lifespan)
FRONTEND = os.environ.get("FRONTEND_DIR",
                          os.path.join(os.path.dirname(__file__), "..", "..", "frontend"))


class TurnRequest(BaseModel):
    device_id: str
    today: str | None = None
    text: str | None = ""
    alternatives: list[str] = []
    source: str = "voice"
    action: str | None = None
    fields: dict | None = None


class DeviceBody(BaseModel):
    device_id: str
    today: str | None = None


@app.get("/api/health")
def health():
    return {"ok": True, "sarvam": False}


@app.post("/api/turn")
def turn(req: TurnRequest):
    if not req.device_id or len(req.device_id) > 100:
        raise HTTPException(400, "device_id required")
    return dialog.handle(req.model_dump())


@app.get("/api/entries")
def get_entries(device_id: str):
    return {"entries": list(reversed(ledger.entries(device_id)))}


@app.delete("/api/entries/{entry_id}")
def delete_entry(entry_id: int, device_id: str):
    if not ledger.delete(device_id, entry_id):
        raise HTTPException(404, "not found")
    return {"ok": True}


@app.get("/api/statement")
def get_statement(device_id: str, contractor: str | None = None):
    key = name_key(contractor) if contractor else None
    return {"rows": ledger.statement(device_id, key)}


@app.post("/api/demo/seed")
def demo_seed(body: DeviceBody):
    """Demo Mode: a few clearly marked sample rows."""
    try:
        today = dt.date.fromisoformat(body.today or "")
    except ValueError:
        today = dt.date.today()
    ledger.clear_demo(body.device_id)
    rows = [
        (6, "work", "Raju", "Sector 14", "full", 800, 200, None),
        (5, "work", "Raju", "Sector 14", "full", 800, 0, None),
        (4, "work", "Raju", "Sector 14", "half", 800, 0, None),
        (3, "payment", "Raju", None, None, None, 0, 1000),
        (2, "work", "Mohan", "DLF Phase 2", "full", 700, 100, None),
    ]
    for days_ago, kind, name, site, shift, rate, adv, amt in rows:
        ledger.add(body.device_id, {
            "kind": kind, "date": (today - dt.timedelta(days=days_ago)).isoformat(), "contractor": name,
            "contractor_key": name_key(name), "site": site, "shift": shift, "rate": rate, "advance": adv,
            "amount": amt, "added_later": False}, demo=True)
    return {"ok": True}


@app.post("/api/demo/clear")
def demo_clear(body: DeviceBody):
    ledger.clear_demo(body.device_id)
    return {"ok": True}


if os.path.isdir(FRONTEND):
    app.mount("/static", StaticFiles(directory=FRONTEND), name="static")

    @app.get("/")
    def index():
        return FileResponse(os.path.join(FRONTEND, "index.html"))

    @app.get("/sw.js")
    def sw():
        return FileResponse(os.path.join(FRONTEND, "sw.js"), media_type="application/javascript")

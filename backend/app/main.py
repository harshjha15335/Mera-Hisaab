"""FastAPI app: the API under /api and the built React app on the same port (3000)."""
import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import stub
from .models import TurnRequest, TurnResponse

DB_PATH = os.environ.get("DB_PATH", str(Path(__file__).resolve().parent.parent / "data" / "hisaab.db"))
STATIC_DIR = Path(os.environ.get("STATIC_DIR", Path(__file__).resolve().parent.parent / "static"))

app = FastAPI(title="Mera Hisaab")


@app.get("/api/health")
def health():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:  # proves SQLite is reachable
        con.execute("SELECT 1")
    return {"ok": True, "sarvam": False}


@app.post("/api/turn", response_model=TurnResponse)
def turn(req: TurnRequest):
    return stub.handle(req)


# Serve the built frontend if it exists (it does inside Docker).
if (STATIC_DIR / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        file = STATIC_DIR / path
        if path and file.is_file() and STATIC_DIR in file.resolve().parents:
            return FileResponse(file)
        return FileResponse(STATIC_DIR / "index.html")

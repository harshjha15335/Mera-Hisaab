"""Ledger: the only code that touches SQLite. All money is whole rupees."""
import datetime as dt
import os
import sqlite3
import threading

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "hisaab.db"))
_lock = threading.Lock()
_conn = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  device_id TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('work', 'payment')),
  date TEXT NOT NULL,
  contractor TEXT NOT NULL,
  contractor_key TEXT NOT NULL,
  site TEXT,
  shift TEXT,
  rate INTEGER,
  advance INTEGER NOT NULL DEFAULT 0,
  amount INTEGER,
  added_later INTEGER NOT NULL DEFAULT 0,
  demo INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_device ON entries(device_id, contractor_key, date);
"""


def connect(path: str | None = None):
    """Open (or reopen) the database. Tests pass ':memory:'."""
    global _conn
    path = path or DB_PATH
    if path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    _conn = sqlite3.connect(path, check_same_thread=False)
    _conn.row_factory = sqlite3.Row
    _conn.executescript(SCHEMA)
    return _conn


def _db():
    return _conn or connect()


def earned(e) -> int:
    """earned = rate for a full day, rate // 2 for a half day.

    For a half day at an odd rate the worker tells us the amount; it is stored in `amount`
    (for work rows `amount` is only this half-day figure; payments are separate rows).
    """
    if e["kind"] != "work" or not e["rate"]:
        return 0
    if e["shift"] != "half":
        return e["rate"]
    return e["amount"] if e["amount"] is not None else e["rate"] // 2


def _row(r):
    d = dict(r)
    d["added_later"] = bool(d["added_later"])
    d["demo"] = bool(d["demo"])
    d["earned"] = earned(d)
    d["confirmed_by_contractor"] = False
    return d


def add(device_id: str, draft: dict, demo: bool = False) -> dict:
    with _lock:
        cur = _db().execute(
            "INSERT INTO entries (device_id, kind, date, contractor, contractor_key, site, shift, rate,"
            " advance, amount, added_later, demo, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (device_id, draft["kind"], draft["date"], draft["contractor"], draft["contractor_key"],
             draft.get("site"), draft.get("shift"), draft.get("rate"), int(draft.get("advance") or 0),
             draft.get("amount"), int(bool(draft.get("added_later"))), int(demo),
             dt.datetime.now().isoformat(timespec="seconds")))
        _db().commit()
        return get(device_id, cur.lastrowid)


def replace(device_id: str, entry_id: int, draft: dict) -> dict:
    """Edit: the old entry is removed and the corrected one saved, in one transaction."""
    with _lock:
        _db().execute("DELETE FROM entries WHERE id=? AND device_id=?", (entry_id, device_id))
    return add(device_id, draft)


def get(device_id: str, entry_id: int):
    r = _db().execute("SELECT * FROM entries WHERE id=? AND device_id=?", (entry_id, device_id)).fetchone()
    return _row(r) if r else None


def entries(device_id: str, contractor_key: str | None = None) -> list[dict]:
    q, args = "SELECT * FROM entries WHERE device_id=?", [device_id]
    if contractor_key:
        q += " AND contractor_key=?"
        args.append(contractor_key)
    q += " ORDER BY date, id"
    return [_row(r) for r in _db().execute(q, args).fetchall()]


def delete(device_id: str, entry_id: int) -> bool:
    with _lock:
        cur = _db().execute("DELETE FROM entries WHERE id=? AND device_id=?", (entry_id, device_id))
        _db().commit()
        return cur.rowcount > 0


def clear_demo(device_id: str):
    with _lock:
        _db().execute("DELETE FROM entries WHERE device_id=? AND demo=1", (device_id,))
        _db().commit()


def contractors(device_id: str) -> dict:
    """contractor_key -> display name, most recent first."""
    out = {}
    for e in reversed(entries(device_id)):
        out.setdefault(e["contractor_key"], e["contractor"])
    return out


def last_work(device_id: str, contractor_key: str | None = None):
    work = [e for e in entries(device_id, contractor_key) if e["kind"] == "work"]
    return work[-1] if work else None


def summary(device_id: str, contractor_key: str) -> dict:
    es = entries(device_id, contractor_key)
    s = {"contractor": es[-1]["contractor"] if es else None, "earned": 0, "advances": 0, "payments": 0}
    for e in es:
        s["earned"] += earned(e)
        s["advances"] += e["advance"] or 0
        s["payments"] += (e["amount"] or 0) if e["kind"] == "payment" else 0
    s["balance"] = s["earned"] - s["advances"] - s["payments"]
    return s


def statement(device_id: str, contractor_key: str | None = None) -> list[dict]:
    """Date-wise rows with a running balance per contractor."""
    rows, running = [], {}
    for e in entries(device_id, contractor_key):
        k = e["contractor_key"]
        pay = e["amount"] if e["kind"] == "payment" else 0
        running[k] = running.get(k, 0) + e["earned"] - (e["advance"] or 0) - (pay or 0)
        rows.append({"id": e["id"], "date": e["date"], "contractor": e["contractor"], "site": e["site"],
                     "kind": e["kind"], "shift": e["shift"], "earned": e["earned"],
                     "advance": e["advance"] or 0, "payment": pay or 0, "balance": running[k],
                     "added_later": e["added_later"], "demo": e["demo"]})
    return rows


def day_count(device_id: str, today: dt.date) -> dict:
    since = (today - dt.timedelta(days=365)).isoformat()
    full, half = set(), set()
    for e in entries(device_id):
        if e["kind"] == "work" and e["date"] >= since:
            (half if e["shift"] == "half" else full).add(e["date"])
    half -= full
    return {"full": len(full), "half": len(half), "dates": sorted(full | half)}


def work_on(device_id: str, date: str):
    return [e for e in entries(device_id) if e["kind"] == "work" and e["date"] == date]

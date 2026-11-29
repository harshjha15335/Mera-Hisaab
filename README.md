# Mera Hisaab

A voice-first wage diary for daily-wage construction workers. After work the worker taps one button and speaks in Hindi, Hinglish or English. The app reads the entry back, takes a spoken correction, saves only after "sahi hai", and answers "Kitna baaki hai?" from the worker's own record.

Every entry is the worker's own account and is labelled **not confirmed by contractor**. It is not proof.

## Run it

With Docker (no `.env` and no keys needed):

```bash
git clone https://github.com/harshjha15335/Mera-Hisaab.git
cd Mera-Hisaab
docker compose up --build
# open http://localhost:3000 in Chrome
```

`docker compose ps` shows `healthy` once the server answers `/api/health`. Entries are kept in a Docker volume across restarts.

| Need | Command |
|---|---|
| Port 3000 is taken | `HOST_PORT=8080 docker compose up` (PowerShell: `$env:HOST_PORT=8080; docker compose up`) |
| Stop | `docker compose down` |
| Stop and delete all entries | `docker compose down -v` |
| Check the running app | `python qa/api_check.py` (acceptance test and edge cases, standard library only) |

Optional settings are listed in `.env.example`. None are required.

Without Docker (Python 3.11+):

```bash
cd backend
python -m venv .venv
. .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --port 3000
# open http://localhost:3000 in Chrome
pytest -q        # parser, dialog and the acceptance test from docs/CONTRACT.md
```

The microphone only works on `localhost` or `https`. A plain `http://192.168.x.x` LAN address will not get mic access. To test on a phone, use an HTTPS tunnel (see `qa/deploy.md`).

## What it does

| Worker says | App replies |
|---|---|
| Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, aath sau dihadi, do sau kharchi mila | Raju, Sector 14, poora din, rate 800. Kamaaye 800, kharchi 200, is entry ka baaki 600. Sahi hai? |
| Nahi, kharchi teen sau tha | Reads the whole entry again with baaki 500 |
| Sahi hai | Save ho gaya. Raju ka kul baaki 500. |
| (no rate given) | Dihadi kitni thi? |
| Kal bhi Raju ke yahan kaam kiya tha | Yesterday's date, last site and rate, marked "added later". Sahi hai? |
| Raju ne hazaar rupaye diye | Raju se 1000 mile. Sahi hai? (warns if it is more than the balance) |
| Raju se kitna baaki hai? | Balance, earned, kharchi and payments |
| Raju ka poora hisaab sunao | Date-by-date statement, then the total |
| Kitne din kaam kiya? | Full and half days in the last 365 days |
| (noise, twice) | Saaf sunai nahi diya. The second failure opens the tap form. |

Also built: Devanagari input (`राजू` matches `Raju`), spoken numbers (`aath sau`, `साढ़े सात सौ`, `dedh hazaar`, `₹1,000`), a history screen with confirmed delete, example sentences to tap, a tap form, Demo Mode data with a badge, an evening reminder, Repeat and Cancel buttons, and clear messages when the mic is denied, the browser is unsupported or the network fails. Nothing is ever saved without confirmation.

## How it works

```mermaid
flowchart LR
  W[Worker voice] --> S[Browser speech recognition hi-IN / en-IN]
  T[Typed sample or tap form] --> API
  S --> API[POST /api/turn - FastAPI]
  API --> P[1. Rules parser reads every utterance]
  P --> D[2. Dialog: ask, offer choices, confirm]
  D --> L[3. Ledger saves only after confirmation]
  L --> DB[(SQLite)]
  API --> R[Reply text] --> V[Browser speech output]
```

| File | Job |
|---|---|
| `backend/app/text.py` | Devanagari to Roman, spelling normalisation, spoken numbers to integers |
| `backend/app/parser.py` | One utterance to intent and fields (contractor, site, shift, rate, kharchi, amount, date). No database access |
| `backend/app/dialog.py` | Keeps the unsaved draft per device, asks for missing fields, reads back, saves on confirm |
| `backend/app/ledger.py` | The only code that touches SQLite. Money in whole rupees |
| `backend/app/main.py` | The API in `docs/CONTRACT.md`, and serves the frontend on port 3000 |
| `frontend/` | Plain HTML, CSS and JS with no build step: mic, speech output, cards, history, settings |

The API follows `docs/CONTRACT.md`. There is one extra read-only endpoint, `GET /api/statement?device_id=`, which the history screen uses for per-contractor totals.

### Trade-offs
- **Rules, not an AI model.** It works with no key, money is predictable, and everything is testable. The cost is that it understands fewer phrasings.
- **Browser speech, not a paid API.** No key is needed. The cost is that it needs a supporting browser (tested target: Chrome) and internet, and the browser vendor's service processes the audio. We do not store audio.
- **The reminder runs in the page.** It fires when the app is open or its tab is alive in the background. There is no push server. On opening the app after the reminder time with no entry for today, a banner shows.

## Limits (honest list)
- The parser has only been tested on typed sentences (`backend/tests` and `qa/api_check.py`). Real mic transcripts still need to be collected (`qa/transcripts.md`) and checked, especially in noise.
- It understands fewer phrasings than an AI model would. When it is unsure it asks instead of guessing, which can mean an extra question (for example "Ramesh ke site pe" asks for the contractor).
- Entries are tied to a random device ID kept in the browser. That is not a login and not secure.
- The diary is not an accepted document for welfare board registration. It can help a worker remember dates and sites for a self-certificate.

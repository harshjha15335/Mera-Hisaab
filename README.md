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
| Port 3000 is taken | Change `"3000:3000"` in `docker-compose.yml` to, for example, `"8080:3000"`, then open `http://localhost:8080` |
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

## What is built and what is tested
"Tested" means it was run and passed (results in [`qa/results.md`](qa/results.md)). "Built" means the code exists but nobody has tried it on a real device yet.

| Feature | Status |
|---|---|
| Log, missing-field question, read-back, voice correction, "sahi hai" saves, payment, balance (typed text, through the API) | Tested: acceptance test 8/8 |
| Same flow typed into the web page | Tested once in a browser on a laptop (preview 600, corrected to 500, saved) |
| Devanagari and Roman names match (`राजू` = `Raju`); spoken numbers (`aath sau`, `साढ़े सात सौ`, `dedh hazaar`, `₹1,000`) | Tested (unit tests and API) |
| Backfill "kal bhi...", day count, date-wise statement, similar-name and same-date questions, overpayment warning | Tested (API) |
| Two failures open the tap form; tap form saves; Repeat; Cancel; Demo Mode seed and clear | Tested (API) |
| Read-back accuracy on 25 typed sentences | 24/25 (96%) on the first run; 25/25 after the one miss was fixed, so that is a regression check. Not microphone transcripts |
| Microphone input (Chrome, `hi-IN`) and spoken replies | Built, **not yet tested** on a device |
| Noise handling, phone use | Built, **not yet tested** |
| Evening reminder (in-page, notification if allowed) | Built, not yet tested |
| History screen with confirmed delete | Built; delete tested through the API |
| PIN lock, Sarvam speech-to-text, welfare self-certificate view | **Not built** (planned) |

Nothing is saved before a yes at read-back. **Known bug ([#48](https://github.com/harshjha15335/Mera-Hisaab/issues/48)):** an unrelated sentence containing a yes-word ("haan", "theek hai", "yes") at that moment is taken as the yes and saves the entry.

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
- **Browser speech, not a paid API.** No key is needed. The cost is that it needs a supporting browser (target: Chrome; not yet tried on a device) and internet, and the browser vendor's service processes the audio. We do not store audio.
- **The reminder runs in the page.** It fires when the app is open or its tab is alive in the background. There is no push server. On opening the app after the reminder time with no entry for today, a banner shows.

## Limits (honest list)
- The parser has only been tested on typed sentences (`backend/tests` and `qa/api_check.py`). Real mic transcripts still need to be collected (`qa/transcripts.md`) and checked, especially in noise.
- It understands fewer phrasings than an AI model would. When it is unsure it asks instead of guessing, which can mean an extra question.
- Entries are tied to a random device ID kept in the browser. That is not a login and not secure.
- The diary is not an accepted document for welfare board registration. It can help a worker remember dates and sites for a self-certificate.

## Privacy
- **Audio is not stored by us.** The browser turns speech into text. In Chrome this uses a server-based recognition service, so the audio goes to the browser vendor ([MDN](https://developer.mozilla.org/docs/Web/API/SpeechRecognition)). We make no promise about what that service does. Typing and the tap form avoid it.
- **What the server keeps:** only confirmed entries (date, contractor name, site, shift, rate, kharchi, payment amount) in one SQLite file. No names of the worker, no phone number, no location, no audio.
- **No login.** Entries are linked to a random device ID stored in the browser. Anyone who has that ID can read those entries, and clearing the browser loses access to them. This is a prototype limit, not security.
- **No third parties.** The page loads nothing from other sites and has no analytics.
- **Demo hosts reset.** On free hosting the SQLite file is wiped when the container sleeps or restarts. Do not keep real records there.
- **Delete:** each entry can be deleted from the history screen; `docker compose down -v` deletes everything on a local install.

## Repository layout
| Path | Owner | What |
|---|---|---|
| `backend/` | Lane A | FastAPI app, parser, dialog, ledger, tests |
| `frontend/` | Lane B | Plain HTML, CSS and JS, served by the backend |
| `docs/` | Lane A | Plan, API contract, message board rules |
| `qa/` | Lane C | `api_check.py`, test results, validation notes, deployment options |
| `deck/` | Lane C | Pitch deck PDF and video script |
| `Dockerfile`, `docker-compose.yml`, `.env.example` | Lane C | One container on port 3000 |

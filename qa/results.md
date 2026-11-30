# Test results (lane C)

Latest run: **30 Nov 2026, about 5:45 am IST**, fresh clone of `main` at `bb84023`, in Docker (no-cache build, no `.env`) on a Windows 11 laptop with Docker Desktop 29.8.0. First run: 29 Nov, about 6:05 pm IST, `main` at `aeff461`.
Rerun: start the app, then `python qa/api_check.py` (standard library only; uses fresh random device IDs, so real entries are untouched).

"Pass" below means the check was run through the HTTP API and passed. Nothing here covers the microphone, speech output or a phone. Those are in the last section; only H1 and H7 have been partly run.

## Summary
| What | 29 Nov, `aeff461` | 30 Nov, `bb84023` | How |
|---|---|---|---|
| Backend unit tests | 70 passed | 120 passed | `cd backend && python -m pytest -q`, Python 3.12.4 |
| Acceptance test (docs/CONTRACT.md) | 8/8 steps pass | 8/8 steps pass | `qa/api_check.py`, HTTP |
| Failure and edge cases | 20/21 pass | 21/21 pass | `qa/api_check.py`, HTTP |
| Read-back accuracy, typed sentences | **24/25 = 96%** (target 95%) | 25/25, after the one miss was fixed | `qa/api_check.py`, HTTP. n = 25, see the limits below |
| Fresh clone, no `.env`, Docker | healthy, `/api/health` ok, `/` 200 | healthy, `/api/health` ok, `/` 200 | no-cache build with the new pins on 30 Nov |

## Acceptance test (CONTRACT.md), fresh device ID
| Step | Expected | Result |
|---|---|---|
| 1. Log flow sentence | preview balance 600 | PASS |
| 2. "Nahi, kharchi teen sau tha", then "Sahi hai" | 500, saved, total 500 | PASS |
| 3. "Kal bhi Raju ke yahan kaam kiya tha", full day, 800, advance 0, confirm | draft is 28 Nov, added later; total 1300 | PASS |
| 4. "Raju ne hazaar rupaye diye", confirm | 300 | PASS |
| 5. "Kitne din kaam kiya?" | 2 full days | PASS |
| 6. Start a draft, "cancel" | totals and rows unchanged | PASS |

## Failure and edge cases
| Case | Result |
|---|---|
| Nothing saved before "sahi hai" | PASS |
| Two recognition failures open the tap form (one does not) | PASS |
| Unclear words: asks again, saves nothing | PASS |
| Missing rate: asks for the dihadi | PASS |
| Missing contractor: asks who | PASS |
| Rate 6000 (limit 5000) not accepted as is | PASS |
| Payment above balance: warns, confirms again, balance goes to -400 (extra paid) | PASS |
| राजू (Devanagari) and Raju (Roman) are one contractor | PASS |
| Similar but different name (Raja after Raju): asks | PASS |
| Second work entry, same contractor and date: asks edit or add | PASS |
| "kal" with future tense is not read as yesterday | PASS |
| Half day at odd rate 801: asks the half-day amount | PASS |
| "Raju ka poora hisaab sunao": date-wise rows | PASS |
| `GET /api/statement` with the contractor in Devanagari | PASS |
| Demo seed marks rows demo; clear removes only demo rows | PASS |
| Another device ID cannot see or delete entries | PASS |
| Own entry can be deleted | PASS |
| Empty or 101-character device ID rejected (400) | PASS |
| Tap form fields reach read-back and save | PASS |
| Repeat gives the same reply and saves nothing | PASS |
| HTML tags typed into a name are not stored | PASS on 30 Nov. Failed on 29 Nov (stored as `<b>raju</b>`); fixed in PR #36 |

## Read-back accuracy
Metric (PLAN.md section 8): share of test sentences whose date, contractor and amounts are correct after read-back. Here a sentence passes only if the **first** reply is a read-back (`confirm`) with the right kind, date, contractor, shift, rate and kharchi (work) or amount (payment). A follow-up question counts as a miss, even if answering it would give the right entry.

**First run: 24 of 25 correct (96%).** The miss:
- "aaj Ramesh ke site pe poora din, dihadi ek hazaar" gets rate and shift right but asks "Kis thekedar ke saath?" because the contractor is not found before "ke site pe". Nothing wrong is saved; it costs one extra question. Filed as BUG (P1, lane A).

**After PR #35 fixed that sentence: 25 of 25.** The parser was changed with this sentence known, so 25/25 is a regression check, not a new accuracy measurement. The 96% is the number from before the parser was fixed against this list.

Limits of this number:
- 25 sentences, written by lane C from PLAN.md phrasing before reading `parser.py`. They are typed text, **not microphone transcripts**. Real hi-IN recognition output (qa/transcripts.md, B1) has not been collected yet, so the real-world figure is unknown.
- Mix: 15 work entries and 10 payments. 11 in Devanagari, 11 in Roman Hinglish, 3 in English. 3 use "kal".
- Use "24 of 25 typed sentences on the first run, 25 of 25 after the fix", never "96% accuracy" or "100% accuracy".

## Windows without Docker (#45 item 5)
PASS on 30 Nov, `bb84023`, Python 3.12.4, new venv: `pip install -r requirements.txt` exit 0 (this is the #43 fix), `uvicorn app.main:app` served `/api/health` ok and `/` 200. Run on port 3055 because the Docker test was using 3000. `requirements-dev.txt` also installs.

## Sentences from lane B's mic test (#45 item 3), sent as text
Sent to `/api/turn` as text on 30 Nov, `bb84023`. **Not spoken into a mic here**; the mic version is still to do.
| Sentence | Result |
|---|---|
| "परसों राजू के साथ पूरा दिन काम किया था आठ सौ" | PASS: date is the day before yesterday, rate 800, added later |
| "राजू के साथ पूरा दिन काम किया", then "राजू ने पाँच सौ एडवांस दिया" | PASS: kharchi 500, still asks the rate |
| "सेक्टर चौदह में ..." | PASS: site "Sector 14" |
| "Ramesh ke site pe poora din, dihadi ek hazaar" | PASS: Ramesh, 1000, straight to read-back |
| "kitne din kaam kiya" with one day saved | PASS: "1 poora din" |

## Unrelated speech at read-back (the "haan" risk), sent as text
30 Nov, `bb84023`. A work entry is waiting for "sahi hai"; an unrelated sentence arrives. **FAIL, 4 of 4 unrelated sentences with a yes-word saved the entry.** Filed as BUG P1 (#48, lane A).
| Sentence at read-back | Expected | Result |
|---|---|---|
| "haan woh dekho gaadi aa rahi hai" | not saved | **FAIL**: saved |
| "arre haan bhai chalo" | not saved | **FAIL**: saved |
| "theek hai kal milte hain" | not saved | **FAIL**: saved |
| "yes sir coming" | not saved | **FAIL**: saved |
| "haan" (a real yes) | saved | PASS |
| "na na na" | not saved | PASS: asks what to change |

## Human tests (H1 and H7 partly run, the rest not run: needs a person, a mic and Chrome)
Fill in **Result** with what actually happened. Leave it blank if not tried.
| # | Test | Device and browser | Result |
|---|---|---|---|
| H1 | Mic permission prompt on `http://localhost:3000`; allow, then deny; the deny message is clear | laptop, Chrome | Partly run by Aarush on 29 Nov, `171eaad`, browser not reported. Deny: **FAIL**, it said it could not hear and to say it again, instead of the permission message (#39). Allow: not reported. Simulated blocked mic on 30 Nov: main `bb84023` still fails; main + PR #41 shows the permission message. A human re-test is needed after #41 |
| H2 | Speak the log flow sentence in a quiet room; read-back matches what was said | laptop, Chrome | |
| H3 | Speak the correction "Nahi, kharchi teen sau tha" | laptop, Chrome | |
| H4 | Speak "Sahi hai"; entry appears in history | laptop, Chrome | |
| H5 | Speak a payment and "Raju se kitna baaki hai?" | laptop, Chrome | |
| H6 | Speak "Raju ka poora hisaab sunao"; statement is read aloud date by date | laptop, Chrome | |
| H7 | Hindi speech output voice exists; if not, text still shows | laptop and phone | Partly run by Aarush on 29 Nov (laptop): replies were spoken; they disliked the accent. Voice name and browser not reported. PR #41 prefers a natural voice (#42); not yet heard |
| H8 | Same log sentence with background noise (TV, traffic recording, fan) at normal voice; count correct out of 5 tries | laptop, Chrome | |
| H9 | Two failed tries in noise open the tap form | laptop, Chrome | |
| H10 | Same flow on an Android phone over HTTPS (needs C2 or a tunnel) | phone, Chrome | |
| H11 | Plain `http://<LAN IP>:3000` on the phone shows a clear mic-blocked message, not a dead button | phone, Chrome | |
| H12 | Repeat and Cancel buttons | laptop, Chrome | |

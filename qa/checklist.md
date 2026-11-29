# Before Submit checklist (PLAN.md section 15)

Run by lane C on **29 Nov 2026, about 6:25 pm IST**, on a fresh clone of `main` at `147e979` (Windows 11, Docker Desktop 29.8.0). Rerun this before posting GO; main will have moved on.

| # | Item | Status | Evidence |
|---|---|---|---|
| 1 | Repo public; no secrets in history | **Pass** | Repo visibility public. 42 commits searched for API keys, tokens, private keys, AWS/GitHub/Slack key patterns and 10-digit phone numbers: no hits. Only `.env.example` was ever committed, no `.env` |
| 2 | Fresh clone: `docker compose up` shows the app at port 3000 with no `.env` | **Pass** | `docker compose build --no-cache` then `up`: container healthy, `GET /` 200, `/api/health` ok. `qa/api_check.py` on that container: acceptance 8/8, edge 20/21, read-back 24/25. `pytest`: 70 passed |
| 3 | At least about 300 lines of our own code | **Pass** | Non-blank lines: backend/app 1004, backend/tests 299, frontend 593, qa/api_check.py 325 |
| 4 | README with setup and diagram; `.env.example` if any variable is used | **Pass** | README has setup, mermaid diagram, status, limits, privacy. `.env.example` lists the optional variables |
| 5 | YouTube link public or unlisted, 3:00 or less, opens in incognito | **Not done** | Script ready (`deck/video-script.md`); recording waits for mic tests H2-H6 |
| 6 | Deck PDF under limits, text selectable | **Pass (draft)** | 9 pages, 152 KB, text extracted on every page. Rebuild after mic tests and user conversations |
| 7 | Live link (if given) opens in incognito and matches the repo | **Not given** | Optional. Options in `qa/deploy.md` |
| 8 | All fields filled; all three posted GO | **Not done** | |

## Open before GO
- BUG P1: HTML tags in a contractor name are stored and rendered (backend A; frontend fix in PR #14).
- BUG P1: "Ramesh ke site pe" misses the contractor (A).
- Human tests H1-H12 in `qa/results.md` (mic, speech output, noise, phone): none run yet.
- C8 asks for a second person on another machine. This run was on Aarush's laptop by his agent, so it does not count as the second-person test.
- User conversations (`qa/validation.md`): none yet.
- Hackathon rules incl. code ownership: link still needed.

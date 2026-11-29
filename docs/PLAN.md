# Mera Hisaab: build plan

Round 2 deadline: **30 Nov 2026, 11:59 pm IST**. Team target: submit by **30 Nov, 6:00 pm**.

## 1. One line
A voice diary where daily-wage construction workers log days, advances and payments in Hindi or Hinglish, then ask "Kitna baaki hai?" to hear what is still owed from their own record.

## 2. Problem and user
- User: a daily-wage construction worker hired at a labour chowk who changes contractors. Typing is slow or hard.
- Problem: he may have no record of his own. An India Exclusion Report chapter says migrant construction workers rarely keep written work records while the employer keeps the only account.
  https://aajeevika.org/wp-content/uploads/2023/10/India-Exclusion-Report_Protection-of-Wages.pdf
- Scale context: about 5.7 crore construction workers registered with welfare boards as of 30 June 2024. Not all are our users.
  https://www.pib.gov.in/PressReleaseIframePage.aspx?PRID=2047450&reg=48&lang=2
- Theme: Public infrastructure and civic services.

## 3. Alternatives and their limits (re-check before the deck)
| Alternative | What it does | Limit for our user |
|---|---|---|
| Memory | No effort | Disputes about dates and amounts are hard to answer |
| Paper note | Cheap | Needs writing; can be lost; no running total |
| Mazdoor Hisab type apps | Employer-side accounts | Record is not the worker's own |
| MajdoorMitra (github.com/dwivedyarvind67/MajdoorMitra) | Voice wage logging, calendar, PDFs | Closest competitor. Worker-reported, unverified, like ours |

**Never claim we are the first or only one.** Our edge to prove in the demo: every entry is read back, corrected by voice, questioned when unclear, replayed date by date at payout, and the core flow runs with no API key.

## 4. Scope (freeze it)
**P0, the one journey (must work by 29 Nov 3 pm for work log, 7 pm for the rest)**
1. Speak a work day. 2. App asks for any missing rate, contractor or shift. 3. Reads it back. 4. Correct by voice. 5. "Sahi hai" saves. 6. Speak a payment. 7. Ask the balance.
Also P0: history screen, typed sample sentences, tap form after two failures, Docker, README.

**P1 (by 29 Nov midnight)**
- Standout: "Raju ka poora hisaab sunao" reads a date-wise payout statement.
- Backfill ("kal bhi..."), marked "added later". Work-day count. Unclear-number choices. Demo Mode data.

**P2 (only if P0 and P1 pass before 30 Nov noon, otherwise list as "planned")**
PIN lock, evening reminder, Sarvam speech-to-text, welfare self-certificate view.

**Out:** contractor accounts, audio storage, payments, AI model calls for money or parsing.

## 5. Voice flow
| Step | Worker says | App replies |
|---|---|---|
| Log | Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, aath sau dihadi, do sau kharchi mila | Raju, Sector 14, poora din, rate 800. Kamaaye 800, kharchi 200, is entry ka baaki 600. Sahi hai? |
| Correct | Nahi, kharchi teen sau tha | Reads whole entry again, baaki 500 |
| Confirm | Sahi hai | Save ho gaya. Raju ka kul baaki 500. |
| Missing | (no rate) | Aaj ki dihadi kitni? |
| Backfill | Kal bhi Raju ke yahan kaam kiya tha | Speaks exact date, last site and rate. Sahi hai? |
| Payment | Raju ne hazaar rupaye diye | Raju se 1000 mile. Sahi hai? Then new balance |
| Balance | Raju se kitna baaki hai? | Balance, earned, advances, payments |
| Statement | Raju ka poora hisaab sunao | Date by date, then total |
| Unclear | noise | Saaf sunai nahi diya. Dobara boliye. (second failure opens tap form) |

## 6. Architecture (diagram first; copy into README)
```mermaid
flowchart LR
  W[Worker voice] --> S[Browser speech recognition hi-IN]
  T[Typed sample or tap form] --> API
  S --> API[POST /api/turn - FastAPI]
  API --> P[1. Rules parser reads every utterance]
  P --> D[2. Dialog: ask or offer choices when unsure]
  D --> L[3. Ledger saves only after confirmation]
  L --> DB[(SQLite)]
  API --> R[Reply text] --> V[Browser speech output]
```
One container, one port (3000). FastAPI serves the frontend (plain HTML, CSS and JavaScript in frontend/, no build step, no framework) and the API.

Trade-offs to say out loud:
- Rules over an AI model: works with no key, predictable money, testable. Cost: understands fewer phrasings.
- Browser speech over a paid API: no key. Cost: needs a supporting browser (test in Chrome) and internet, audio is processed by the browser vendor's service, no guarantee from us.

## 7. Known risks to test early
- hi-IN recognition may return Devanagari, digits or Hinglish spellings. Lane B posts real transcripts; lane A parses all forms.
- Microphone needs localhost or HTTPS. A plain http LAN address will not work.
- A Hindi speech-output voice may be missing on a device. Always show the text.
- Contractor names must match across scripts (राजू and Raju).

## 8. Judging approach
The official rules (section 16) publish no judging weights. The percentages below come from our reference slide (@askyukta), used only as a checklist.
| Slide criterion | Weight | What we show | Owner |
|---|---|---|---|
| Technical execution: core works live | 25% | Real mic to saved entry, no mocks | A, B |
| Innovation: not a wrapper | 20% | Correction, clarifying questions, payout statement | A |
| Problem: named user and one stat | 15% | Section 2 | C |
| Impact: who uses, who pays | 15% | Workers use. Payer unproven: test free for workers, NGO or welfare partner sponsors | C |
| Demo: scripted and rehearsed | 15% | Section 12, backup recording | C |
| UX: one clean flow | 10% | One mic button, large cards | B |

Validation (do not skip, do not invent): talk to 2 or 3 potential users or people close to the work, with consent, no names stored. If nobody is reached, the deck says "not yet validated with workers".
Success metric: share of test sentences whose date, contractor and amounts are correct after read-back. Target 95%. Report only the measured number and sample size.

## 9. Who does what
Swap lanes tonight if skills differ; ownership of folders moves with the lane.

| Lane | Person | Role (slide: thinker, builder, storyteller) | Owns |
|---|---|---|---|
| A Brain | Harsh | Thinker, integrator, answers technical questions | backend/, docs/CONTRACT.md, docs/PLAN.md, CLAUDE.md |
| B Voice and screen | Pavit | Builder | frontend/, qa/transcripts.md |
| C Ship and story | Aarush | Storyteller, release owner | Dockerfile, docker-compose.yml, .dockerignore, .env.example, README.md, qa/ (other files), deck/ |

Lane A creates the first skeleton, including a minimal Dockerfile and compose file. After it merges, those pass to lane C. .gitignore: anyone may add lines.

## 10. Tasks
Status as of 29 Nov. Base is PR #3 (merged). "Tested" means automated tests or API checks that were run. Mic and speech output stay untested until a human tries them on a device.
| ID | Task | Done when | Needs | By (29 Nov unless noted) | Status |
|---|---|---|---|---|---|
| A0 | Board issue, skeleton, stub /api/turn | docker compose up shows the page; stub replies | - | 1:30 am | Done (PR #3 replaced the PR #2 skeleton) |
| A1 | SQLite ledger and money rules | acceptance totals pass in tests | A0 | 11 am | Done, tested |
| A2 | Parser: Hinglish, Devanagari, digits, number words | tests for every flow sentence pass | B1 | 1 pm | Done for flow sentences, tested; waiting for qa/transcripts.md (B1) |
| A3 | Dialog: missing field, confirm, correct, cancel | log flow works through the API | A1, A2 | 3 pm | Done, tested; fixes in PRs #4-#7 |
| A4 | Payment and balance | 500 to 1300 to 300 passes | A3 | 5 pm | Done, acceptance test passes |
| A5 | Payout statement, backfill, Demo Mode seed and clear | tests pass | A4 | 9 pm | Done: statement by typed sentence and GET /api/statement checked on Demo data; backfill and demo seed/clear tested |
| A6 | Ambiguous numbers, similar names, day count | tests pass | A4 | 11 pm | Mostly done: similar names, day count, dihadi-or-kharchi choice. More ambiguous-number cases after B1 |
| B1 | Mic spike: record 20 real transcripts (hi-IN and en-IN) | qa/transcripts.md merged; board told | A0 | 10 am | Not started (qa/transcripts.md missing) |
| B2 | Main screen: mic, transcript, cards, state | works against stub | A0 | 1 pm | Built in PR #3; page loads, mic untested |
| B3 | Speech output, Repeat, Cancel | replies spoken or shown | B2 | 2 pm | Built in PR #3; speech output untested |
| B4 | Connect real API | voice to saved entry on a laptop | A3, B3 | 3 pm | Built in PR #3; voice to saved entry untested |
| B5 | History screen, sample sentences, tap form | every flow testable without mic | B4 | 7 pm | Built in PR #3; typed and tap flows reach the API |
| B6 | Statement view, Demo Mode badge, errors | no dead ends | A5 | 11 pm | Partly built: Demo badge present; statement view to check |
| B7 | Test on a phone and in noise | results written down | C2 | 30 Nov 10 am | Lane B to update |
| C1 | Harden Docker, .env.example | fresh clone starts with no .env | A0 | 11 am | Done, PR #10: pinned base image, non-root, healthcheck, PORT; laptop fresh-clone check passed |
| C2 | Early HTTPS deployment (optional bonus, helps phone testing) | public URL shows main screen | C1 | 3 pm | Options compared (qa/deploy.md, PR #13); nothing deployed. Phone tests via Cloudflare quick tunnel |
| C3 | Talk to 2-3 users; verify competitors; read rules incl. code ownership | notes in qa/validation.md, no personal data | - | 7 pm | Partly: questions ready, competitors re-checked (MazdoorMitra is direct), PR #12. No conversations yet; rules link needed |
| C4 | Acceptance and failure testing; file BUG messages | qa/results.md | B4 | 11 pm | Done, PR #11: acceptance 8/8, edge 20/21, read-back 24/25 typed; 2 BUGs filed. Mic tests H1-H12 for humans |
| C5 | README: setup, diagram, limits | a new person can run it | C1 | 30 Nov 11 am | Done, PR #15: setup, status table, limits, privacy |
| C6 | Deck PDF | section 13 covered as selectable text | C3, C4 | 30 Nov 3 pm | Draft, PR #16: 9 pages, text selectable. Rebuild after mic tests |
| C7 | Backup recording, then final video | 3 minutes or less, public or unlisted | features frozen | 30 Nov 4 pm | Script done, PR #17. Recording waits for mic tests |
| C8 | Fresh-clone test by a second person | works on another machine | all | 30 Nov 5 pm | Agent fresh-clone checklist passed (qa/checklist.md, PR #18). Second person still needed |
| C9 | Submission (Harsh clicks Submit) | all three say GO on the board | C6-C8 | 30 Nov 6 pm | Not started |

## 11. Timeline (slide order: freeze, core, standout, integrate, deploy, freeze and submit)
| When (IST) | Goal | Checkpoint on board |
|---|---|---|
| 29 Nov 12:30-1:30 am | Setup, scope frozen, skeleton | Everyone posts STATUS after a test comment and push |
| 1:30-9 am | Sleep | - |
| 9 am-3 pm | Core journey end to end | CP1 3 pm: spoken work day saved. If not, drop all P1 |
| 3-7 pm | Rest of P0 | CP2 7 pm: P0 passes |
| 7 pm-midnight | Standout and P1, edge tests | CP3 midnight: acceptance test passes from a fresh clone |
| 30 Nov 8 am-noon | Deploy, polish, README, backup recording | Noon: FEATURE FREEZE, bug fixes only |
| Noon-5 pm | Video, deck, second-machine test | CP4 5 pm: GO or NO-GO |
| 6 pm | Submit | Hours left over are buffer for a failed link check |

## 12. Video script (3 minutes max; opening follows the pitch slide)
| Time | Content |
|---|---|
| 0:00-0:10 | Problem: the only account is often the employer's |
| 0:10-0:25 | Solution in one sentence |
| 0:25-0:35 | Edge: read-back, voice correction, no key needed |
| 0:35-0:45 | Impact and who it is for |
| 0:45-2:30 | Live, uncut: log, correct, save, payment, balance, statement, one noisy or unclear case |
| 2:30-2:55 | What is built, what is not, trade-offs |
Rehearse twice with a timer. Show only real behaviour.

## 13. Deck contents (PDF; judges read the words, not the pictures, so every key point is text)
Required by the rules (section 16): problem and solution, who it is for and how many, what it depends on and what happens if it gets costly or stops, launch plan. The rules pasted on 29 Nov name no page or size limit; the earlier "30 pages, 10 MB" is unconfirmed, so stay well under it.
1. Problem and solution. 2. Users and how many there could be, with source and limits. 3. Alternatives. 4. How it works. 5. Dependencies: browser speech recognition and synthesis, hosting, Sarvam only if built, each with cost, what happens if it gets costly or stops (check current prices). 6. Launch plan: 20 workers at one labour chowk through a local contact or NGO (not yet arranged), then expand. 7. Measured results. 8. Privacy and limits.

## 14. Questions to prepare (Harsh owns technical ones)
| Question | Honest answer to prepare |
|---|---|
| Why this problem? | Section 2 |
| What is different? | Section 3; no uniqueness claim |
| What is actually built? | Read qa/results.md |
| If speech fails? | Retry, tap form, nothing saved unconfirmed |
| How will it scale? | Prototype uses SQLite in one container; a real service needs accounts, a managed database and a paid speech provider |
| Costs? | State verified figures only |
| Data protection? | No audio stored by us; browser vendor processes speech; entries scoped to a random device ID, which is NOT secure login; PIN only if built |

## 15. Before Submit (submit works once)
- [ ] Repo public; no secrets in history
- [ ] Fresh clone: `docker compose up` shows the app at port 3000 with no .env (our app, not a default server page)
- [ ] At least about 300 lines of our own code, written during the hackathon (not a lightly changed template)
- [ ] README with setup and diagram; .env.example if any variable is used
- [ ] YouTube link public or unlisted, 3 minutes or less, opens in incognito
- [ ] Deck PDF under limits, text selectable
- [ ] Live link (optional, small bonus, never counts against us) opens in incognito and matches the repo; keep it up through evaluation
- [ ] A friend downloads the code from GitHub and starts it (C8)
- [ ] All fields filled; all three posted GO
Warning: a saved draft that is never submitted is submitted automatically at the deadline. Keep the draft's links correct. A verified submission cannot be changed.

## 16. Official Round 2 rules (copied from the dashboard by Harsh, 29 Nov)
Brief: a working voice-first prototype for India. The main task is done by speaking. One core flow that works end to end, not a full product. One submission per team, **only once, by 30 Nov, 11:59 pm**.

1. **Code on GitHub**: we start your app from this code; if it does not start, the build cannot move ahead.
   - Project public. Include `docker-compose.yml` so the app starts with one command.
   - Expose a port in it (e.g. `3000:3000`); that port must show the app, not a default server page.
   - Must start and show its main screen without any secret keys. A feature that needs a key may show "key not set".
   - If environment variables are used, add `.env.example` with placeholders; the app must start without `.env`.
   - Own code written during the hackathon, about 300 lines or more. A starter template with small changes fails.
2. **Demo video on YouTube**: public or unlisted, 3 minutes or less, showing the product working.
3. **Pitch deck (PDF)**: they read the words, not the pictures. Cover: (1) problem and solution, (2) who it is for and how many there could be, (3) what it depends on (voice tools, AI models, other services) and what happens if they get costly or stop working, (4) launch plan: first users and growth.
4. **Live link (optional)**: a small bonus if it works; not having one never counts against you; self-hosted.
- Tip from the rules: before submitting, have a friend download the code from GitHub and start it.
- Dates: R2 results and finale shortlist 2 Dec; finale on campus 13 Dec.
- The dashboard FAQ has answers we have not copied yet. Copy them here if they change anything: real-time voice and accuracy expectations, Docker Compose template, resubmission after a failed `docker compose up`, how long the repo and live link must stay up, whether the video must show live voice.

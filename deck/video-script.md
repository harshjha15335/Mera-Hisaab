# Video script (3:00 max, target 2:55)

Follows PLAN.md section 12. Show only behaviour that passed testing (qa/results.md).
Speaking pace is about 2.5 words a second, so each narration block is sized to its slot. Rehearse twice with a timer.

**Gate before recording.** The live part needs a working mic. Record it only after H2 to H6 in qa/results.md pass on the recording laptop. If the mic fails on the day, type the same sentences into the box on screen and say once: "Mic ki jagah type kar raha hoon, flow wahi hai." Never cut between takes inside the live part.

**Set-up**
- `docker compose up --build`, Chrome at `http://localhost:3000`, mic allowed, volume up so the spoken reply is heard.
- Fresh device (Settings: clear data, or a new Chrome profile) so the totals start at zero. **Do not use Demo Mode** for the live part; it is real input.
- Screen recorder at 1080p capturing the mic and system audio. Quiet room for the main take.
- Phone or a second tab playing traffic or crowd noise for the unclear case.

| Time | On screen | Narration (English, or say it in Hindi) | Words |
|---|---|---|---|
| 0:00–0:10 | Deck slide 2 | "A daily-wage construction worker often has no record of his own. The only account of his days and payments is the contractor's." | 23 |
| 0:10–0:25 | Deck slide 1 | "Mera Hisaab is a voice diary. After work, he taps one button and says in Hindi what he did and what he was paid. Then he can ask: kitna baaki hai?" | 32 |
| 0:25–0:35 | Deck slide 5 | "Every entry is read back and corrected by voice before it is saved. It runs on rules, with no API key and no AI model." | 24 |
| 0:35–0:45 | Deck slide 3 | "It is for workers at labour chowks who change contractors. The record is his own, marked not confirmed by contractor." | 20 |
| 0:45–2:30 | App, live and uncut (below) | Short lines only; let the app's replies play | - |
| 2:30–2:55 | Deck slide 8 | "Built and tested: the full flow, 8 of 8 acceptance steps, and typed sentences read back correctly: 24 of 25 first try, all 25 after one fix. Not yet tested: real speech in noise, phones, and workers. Trade-off: rules understand fewer phrasings, so it asks instead of guessing." | 46 |

## Live part, 0:45 to 2:30 (about 105 seconds)
Say each line into the mic, wait for the read-back to finish, then do the next. Approximate times assume about 10 seconds a turn.

| ~Time | Say | Expected reply (tested through the API and typed in the page) |
|---|---|---|
| 0:45 | "Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, aath sau dihadi, do sau kharchi mila" | Raju, Sector 14, poora din, rate 800. Kamaaye 800, kharchi 200, is entry ka baaki 600. Sahi hai? |
| 1:00 | "Nahi, kharchi teen sau tha" | Reads the whole entry again, baaki 500 |
| 1:10 | "Sahi hai" | Save ho gaya. Raju ka kul baaki 500. |
| 1:20 | "Kal bhi Raju ke yahan kaam kiya tha" | Yesterday's date, last site and rate, "added later". Answer any question it asks (poora din, aath sau, kharchi nahi), then "Sahi hai" → kul baaki 1300 |
| 1:45 | "Raju ne hazaar rupaye diye" → "Sahi hai" | Raju se 1000 mile. Then kul baaki 300 |
| 2:00 | "Raju ka poora hisaab sunao" | Date-by-date statement read aloud, then the total 300 |
| 2:15 | (play noise) mumble something unclear, twice in a row. Avoid "haan", "na" or "nahi" in the mumble: those are read as yes or no | "Saaf sunai nahi diya. Dobara boliye." The second failure opens the tap form. Narrate: "When it can't hear, it asks again, and after two tries it offers a form. Nothing is saved without sahi hai." |

If time is short, cut the backfill (1:20) first, never the correction or the statement.

## After recording
- Check the length is 3:00 or less.
- Upload to YouTube as **Unlisted**, open the link in an incognito window, and paste it in the board as a STATUS.
- Until #48 is fixed, also avoid "theek", "yes" and "ok" near the mic at read-back, in any sentence: they save the entry. Do not narrate that noise can never save an entry.
- If anything in the video differs from qa/results.md, fix the video or update qa/results.md with what really happened.

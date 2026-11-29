# Contract between lanes (only lane A edits)

Version 2. Port 3000. All money is integer rupees. Dates are YYYY-MM-DD in the user's local time.

## Endpoints
| Method and path | Body or query | Returns |
|---|---|---|
| GET /api/health | - | {"ok": true, "sarvam": false} |
| POST /api/turn | TurnRequest | TurnResponse |
| GET /api/entries | ?device_id= | {"entries": [Entry]} |
| DELETE /api/entries/{id} | ?device_id= | {"ok": true} (UI asks first) |
| GET /api/statement | ?device_id=&contractor= (contractor optional; any script, matched by contractor_key) | {"rows": [StatementRow]} oldest first |
| POST /api/demo/seed | {"device_id"} | {"ok": true}; rows have demo=true |
| POST /api/demo/clear | {"device_id"} | removes only demo rows |

## TurnRequest
```json
{"device_id": "random uuid kept in the browser",
 "today": "2026-11-29",
 "text": "आज राजू के साथ पूरा दिन काम किया",
 "alternatives": [],
 "source": "voice",
 "action": null,
 "fields": null}
```
source: voice | typed | tap. action: null | confirm | cancel | repeat | fail (recognition failed, text empty).
fields: used by the tap form, same keys as draft.

## TurnResponse
```json
{"state": "confirm",
 "say": "राजू, सेक्टर 14, पूरा दिन ... सही है?",
 "show": "Raju, Sector 14, poora din, rate 800. Sahi hai?",
 "draft": {"kind": "work", "date": "2026-11-29", "contractor": "Raju", "site": "Sector 14",
           "shift": "full", "rate": 800, "advance": 200, "amount": null, "added_later": false},
 "missing": null,
 "choices": [],
 "summary": {"contractor": "Raju", "earned": 800, "advances": 200, "payments": 0, "balance": 600},
 "rows": [],
 "show_form": false}
```
- state: idle | need_field | choose | confirm | saved | answer | error
- say: Hindi in Devanagari for speech output. show: Roman text on screen.
- missing: contractor | rate | shift | amount | null
- choices: [{"label": "700", "value": "700"}]. Tapping or saying one sends it back as text.
- summary in state confirm is a preview of THIS draft only. In saved and answer it is the contractor's total.
- rows (statement, day list, all-contractor balance): [{"date", "contractor", "site", "kind", "shift", "earned", "advance", "payment", "balance", "added_later"}]
- StatementRow = the rows keys plus "id" and "demo". balance is the running balance for that row's contractor. Without contractor, all contractors are listed, each with its own running balance.
- The server keeps the unsaved draft and failure count per device_id. Two failures in a row set show_form=true.

## Entry
id, device_id, kind (work|payment), date, contractor, contractor_key, site, shift (full|half|null), rate, advance, amount, added_later, demo, created_at.
Always show the label "not confirmed by contractor".

## Rules
- earned = rate (full) or rate // 2 (half; if odd, ask the user for the half-day amount)
- balance per contractor = earned - advances - payments
- Day count: distinct work dates in the last 365 days, full and half shown separately
- Payment larger than balance: warn, confirm again, show extra paid
- Rate must be 1 to 5000; amounts cannot be negative
- Second work entry on one date: ask edit or add; count the date once
- contractor_key: lowercase transliteration so राजू and Raju match. Similar but different names: ask.
- "kal" with past tense means yesterday; otherwise ask

## Internal (lane A)
parser.parse(text, expecting) -> intent, fields, ambiguities. No database access.
dialog.handle(request) -> TurnResponse. ledger.* is the only code touching SQLite.

## Acceptance test (fresh device_id)
1. Log flow sentence: preview balance 600.
2. "Nahi, kharchi teen sau tha": 500. "Sahi hai": saved, total 500.
3. Backfill yesterday, full day, 800, advance 0, confirm: 1300.
4. "Raju ne hazaar rupaye diye", confirm: 300.
5. Day count: 2 full days.
6. Start any draft, "cancel": totals unchanged.

"""Lane C black-box checks against a running Mera Hisaab server (docker compose up).

Usage:  python qa/api_check.py [base_url]      default http://localhost:3000
Uses only the Python standard library. Every check uses a fresh random device_id,
so it never touches real entries. Expected values come from docs/CONTRACT.md and
docs/PLAN.md, not from the parser code.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3000").rstrip("/")
TODAY = "2026-11-29"
YESTERDAY = "2026-11-28"
results = []  # (section, name, ok, detail)


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, None


def turn(dev, text="", action=None, source="typed", fields=None):
    status, r = call("POST", "/api/turn", {"device_id": dev, "today": TODAY, "text": text,
                                           "alternatives": [], "source": source,
                                           "action": action, "fields": fields})
    assert status == 200, f"/api/turn returned {status}"
    return r


def entries(dev):
    return call("GET", "/api/entries?device_id=" + urllib.parse.quote(dev))[1]["entries"]


def new_dev():
    return "qa-" + uuid.uuid4().hex


def check(section, name, ok, detail=""):
    results.append((section, name, bool(ok), detail))


def run(section, name, fn):
    try:
        ok, detail = fn()
    except Exception as e:  # a crash is a failed check, not a crashed script
        ok, detail = False, f"exception: {e}"
    check(section, name, ok, detail)


def bal(r):
    return (r.get("summary") or {}).get("balance")


LOG = ("Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, "
       "aath sau dihadi, do sau kharchi mila")


# ---------------------------------------------------------------- acceptance
def acceptance():
    S = "Acceptance (CONTRACT.md)"
    dev = new_dev()
    r = turn(dev, LOG)
    check(S, "1. Log flow sentence: preview balance 600",
          r["state"] == "confirm" and bal(r) == 600, f"state={r['state']} balance={bal(r)}")
    r = turn(dev, "Nahi, kharchi teen sau tha")
    check(S, "2a. 'Nahi, kharchi teen sau tha': 500", bal(r) == 500, f"balance={bal(r)}")
    r = turn(dev, "Sahi hai")
    check(S, "2b. 'Sahi hai': saved, total 500",
          r["state"] == "saved" and bal(r) == 500, f"state={r['state']} balance={bal(r)}")
    r = turn(dev, "Kal bhi Raju ke yahan kaam kiya tha")
    d = r.get("draft") or {}
    steps = [f"{r['state']}:{r.get('missing')}"]
    # Answer whatever is still asked with the values the test gives: full day, 800, advance 0.
    for _ in range(4):
        if r["state"] == "confirm":
            break
        ans = {"shift": "poora din", "rate": "aath sau", "advance": "kharchi nahi"}.get(r.get("missing"), "poora din")
        if r["state"] == "choose" and r.get("choices"):
            ans = r["choices"][0]["value"]
        r = turn(dev, ans)
        steps.append(f"{r['state']}:{r.get('missing')}")
    d = r.get("draft") or {}
    if r["state"] == "confirm" and d.get("advance"):
        r = turn(dev, "kharchi zero")
        d = r.get("draft") or {}
    check(S, "3a. Backfill draft is yesterday, full, 800, advance 0, added later",
          (d.get("date"), d.get("shift"), d.get("rate"), d.get("advance") or 0, d.get("added_later"))
          == (YESTERDAY, "full", 800, 0, True), f"draft={_short(d)} path={' > '.join(steps)}")
    r = turn(dev, "sahi hai")
    check(S, "3b. Confirm backfill: 1300", r["state"] == "saved" and bal(r) == 1300,
          f"state={r['state']} balance={bal(r)}")
    r = turn(dev, "Raju ne hazaar rupaye diye")
    pre = r["state"]
    r = turn(dev, "sahi hai")
    check(S, "4. 'Raju ne hazaar rupaye diye', confirm: 300", r["state"] == "saved" and bal(r) == 300,
          f"first={pre} then state={r['state']} balance={bal(r)}")
    r = turn(dev, "Kitne din kaam kiya?")
    show = r.get("show", "")
    check(S, "5. Day count: 2 full days", r["state"] == "answer" and "2" in show, f"show={show!r}")
    before = [(e["id"], e["advance"], e["amount"]) for e in entries(dev)]
    turn(dev, "Aaj Raju ke saath poora din kaam kiya, aath sau dihadi")
    r = turn(dev, "cancel")
    after = [(e["id"], e["advance"], e["amount"]) for e in entries(dev)]
    r2 = turn(dev, "Raju se kitna baaki hai?")
    check(S, "6. Draft then 'cancel': totals unchanged",
          before == after and bal(r2) == 300, f"rows {len(before)}->{len(after)}, balance={bal(r2)}")


def _short(d):
    keys = ("kind", "date", "contractor", "shift", "rate", "advance", "amount", "added_later")
    return {k: d.get(k) for k in keys if d.get(k) not in (None, False)}


# ---------------------------------------------------------------- failure and edge cases
def saved_work(dev, text=LOG):
    r = turn(dev, text)
    if r["state"] == "confirm":
        r = turn(dev, "sahi hai")
    return r


def failures():
    S = "Failure and edge cases"

    def nothing_saved_unconfirmed():
        dev = new_dev()
        turn(dev, LOG)
        return entries(dev) == [], f"entries before confirm={len(entries(dev))}"
    run(S, "Nothing saved before 'sahi hai'", nothing_saved_unconfirmed)

    def two_failures_form():
        dev = new_dev()
        r1 = turn(dev, "", action="fail")
        r2 = turn(dev, "", action="fail")
        return (not r1["show_form"] and r2["show_form"]), \
            f"1st state={r1['state']} form={r1['show_form']}; 2nd form={r2['show_form']} show={r2['show']!r}"
    run(S, "Two recognition failures open the tap form (not one)", two_failures_form)

    def noise_text():
        dev = new_dev()
        r = turn(dev, "hmm haan wo kya")
        return r["state"] in ("error", "need_field", "idle") and entries(dev) == [], \
            f"state={r['state']} show={r['show']!r}"
    run(S, "Unclear words: asks again, saves nothing", noise_text)

    def missing_rate():
        dev = new_dev()
        r = turn(dev, "Aaj Raju ke saath poora din kaam kiya")
        return r["state"] == "need_field" and r["missing"] == "rate", \
            f"state={r['state']} missing={r['missing']} show={r['show']!r}"
    run(S, "Missing rate: asks for the dihadi", missing_rate)

    def missing_contractor():
        dev = new_dev()
        r = turn(dev, "Aaj poora din kaam kiya, aath sau dihadi")
        return r["state"] == "need_field" and r["missing"] == "contractor", \
            f"state={r['state']} missing={r['missing']} show={r['show']!r}"
    run(S, "Missing contractor: asks who", missing_contractor)

    def rate_too_high():
        dev = new_dev()
        r = turn(dev, "Aaj Raju ke saath poora din kaam kiya, 6000 dihadi")
        d = r.get("draft") or {}
        return not (r["state"] == "confirm" and d.get("rate") == 6000), \
            f"state={r['state']} rate={d.get('rate')} show={r['show']!r}"
    run(S, "Rate 6000 (above 5000) is not accepted as is", rate_too_high)

    def overpay():
        dev = new_dev()
        saved_work(dev)  # balance 600
        r1 = turn(dev, "Raju ne hazaar rupaye diye")
        r2 = turn(dev, "sahi hai")
        r3 = r2 if r2["state"] == "saved" else turn(dev, "sahi hai")
        warned = any(w in (r1["show"] + r2["show"]).lower() for w in ("zyada", "jyada", "more", "extra", "adhik"))
        return warned and r3["state"] == "saved" and bal(r3) == -400, \
            f"1st={r1['state']} {r1['show']!r} | 2nd={r2['state']} | final balance={bal(r3)}"
    run(S, "Payment above balance: warns, confirms again, shows extra paid", overpay)

    def script_match():
        dev = new_dev()
        saved_work(dev, "आज राजू ठेकेदार के साथ सेक्टर 14 में पूरा दिन काम किया, आठ सौ दिहाड़ी, दो सौ खर्ची मिला")
        r = turn(dev, "Raju se kitna baaki hai?")
        return bal(r) == 600, f"balance={bal(r)} show={r['show']!r}"
    run(S, "राजू (Devanagari) and Raju (Roman) are one contractor", script_match)

    def similar_names():
        dev = new_dev()
        saved_work(dev)
        r = turn(dev, "Aaj Raja ke saath poora din kaam kiya, aath sau dihadi")
        return r["state"] == "choose", f"state={r['state']} show={r['show']!r}"
    run(S, "Similar but different name (Raja after Raju): asks", similar_names)

    def same_date():
        dev = new_dev()
        saved_work(dev)
        r = turn(dev, "Aaj Raju ke saath poora din kaam kiya, nau sau dihadi")
        return r["state"] == "choose", f"state={r['state']} show={r['show']!r} choices={[c['label'] for c in r['choices']]}"
    run(S, "Second work entry, same contractor and date: asks edit or add", same_date)

    def kal_future():
        dev = new_dev()
        r = turn(dev, "Kal Raju ke yahan kaam karunga, aath sau dihadi")
        d = r.get("draft") or {}
        return not (r["state"] == "confirm" and d.get("date") == YESTERDAY), \
            f"state={r['state']} date={d.get('date')} show={r['show']!r}"
    run(S, "'kal' without past tense is not silently read as yesterday", kal_future)

    def odd_half():
        dev = new_dev()
        r = turn(dev, "Aaj Raju ke saath aadha din kaam kiya, 801 dihadi")
        return r["state"] in ("need_field", "choose") and r["missing"] == "amount", \
            f"state={r['state']} missing={r['missing']} show={r['show']!r}"
    run(S, "Half day at an odd rate (801): asks the half-day amount", odd_half)

    def statement():
        dev = new_dev()
        saved_work(dev)
        r = turn(dev, "Raju ka poora hisaab sunao")
        rows = r.get("rows") or []
        return r["state"] == "answer" and len(rows) == 1 and rows[0]["date"] == TODAY, \
            f"state={r['state']} rows={len(rows)} show={r['show'][:80]!r}"
    run(S, "'Raju ka poora hisaab sunao' gives date-wise rows", statement)

    def statement_endpoint():
        dev = new_dev()
        saved_work(dev)
        s, j = call("GET", f"/api/statement?device_id={dev}&contractor=" + urllib.parse.quote("राजू"))
        rows = (j or {}).get("rows", [])
        return s == 200 and len(rows) == 1 and rows[0]["balance"] == 600, f"status={s} rows={rows[:1]}"
    run(S, "GET /api/statement with contractor in Devanagari", statement_endpoint)

    def demo():
        dev = new_dev()
        saved_work(dev)
        s1, _ = call("POST", "/api/demo/seed", {"device_id": dev, "today": TODAY})
        n_seed = len(entries(dev))
        demo_rows = sum(1 for e in entries(dev) if e["demo"])
        s2, _ = call("POST", "/api/demo/clear", {"device_id": dev})
        left = entries(dev)
        return s1 == s2 == 200 and demo_rows > 0 and len(left) == 1 and not left[0]["demo"], \
            f"seeded total={n_seed} demo={demo_rows}, after clear={len(left)}"
    run(S, "Demo seed marks rows demo; clear removes only demo rows", demo)

    def device_scope():
        a, b = new_dev(), new_dev()
        saved_work(a)
        eid = entries(a)[0]["id"]
        s, _ = call("DELETE", f"/api/entries/{eid}?device_id={b}")
        return s == 404 and len(entries(a)) == 1 and entries(b) == [], f"delete by other device -> {s}"
    run(S, "Another device_id cannot see or delete entries", device_scope)

    def delete_own():
        dev = new_dev()
        saved_work(dev)
        eid = entries(dev)[0]["id"]
        s, _ = call("DELETE", f"/api/entries/{eid}?device_id={dev}")
        return s == 200 and entries(dev) == [], f"status={s}"
    run(S, "Own entry can be deleted", delete_own)

    def bad_device():
        s1, _ = call("POST", "/api/turn", {"device_id": "", "text": "hi"})
        s2, _ = call("POST", "/api/turn", {"device_id": "x" * 101, "text": "hi"})
        return s1 == 400 and s2 == 400, f"empty -> {s1}, 101 chars -> {s2}"
    run(S, "Empty or over-long device_id rejected", bad_device)

    def tap_form():
        dev = new_dev()
        r = turn(dev, source="tap", fields={"kind": "work", "date": TODAY, "contractor": "Raju",
                                            "site": "Sector 14", "shift": "full", "rate": 800, "advance": 200})
        r2 = turn(dev, "sahi hai") if r["state"] == "confirm" else r
        return r["state"] == "confirm" and r2["state"] == "saved" and bal(r2) == 600, \
            f"tap -> {r['state']} balance={bal(r)}; confirm -> {r2['state']} {bal(r2)}"
    run(S, "Tap form fields reach read-back and save", tap_form)

    def repeat():
        dev = new_dev()
        r1 = turn(dev, LOG)
        r2 = turn(dev, action="repeat")
        return r2["show"] == r1["show"] and entries(dev) == [], f"same={r2['show'] == r1['show']}"
    run(S, "Repeat gives the same reply and saves nothing", repeat)

    def html_name():
        dev = new_dev()
        r = turn(dev, "Aaj <b>Raju</b> ke saath poora din kaam kiya, aath sau dihadi")
        return "<b>" not in (r.get("draft") or {}).get("contractor", ""), \
            f"contractor={(r.get('draft') or {}).get('contractor')!r}"
    run(S, "HTML tags in speech do not reach the contractor name", html_name)


# ---------------------------------------------------------------- read-back accuracy
# Written by lane C from PLAN.md phrasing, before reading parser.py. Typed text, NOT mic transcripts.
# (text, kind, date, contractor_key, shift, rate, advance, amount)
SENTENCES = [
    ("aaj Suresh ke yahan poora din kaam kiya 700 dihadi", "work", TODAY, "suresh", "full", 700, 0, None),
    ("आज सुरेश ठेकेदार के यहाँ पूरा दिन काम किया सात सौ रुपये दिहाड़ी", "work", TODAY, "suresh", "full", 700, 0, None),
    ("आज मोहन के साथ आधा दिन काम किया दिहाड़ी 600", "work", TODAY, "mohan", "half", 600, 0, None),
    ("Mohan ke saath half day kiya rate 600 kharchi 100", "work", TODAY, "mohan", "half", 600, 100, None),
    ("आज राजू के साथ पूरा दिन काम किया 800 दिहाड़ी 200 खर्ची", "work", TODAY, "raju", "full", 800, 200, None),
    ("aaj Raju thekedar ke paas full day, 900 rupay dihadi, 150 kharchi liya", "work", TODAY, "raju", "full", 900, 150, None),
    ("कल राजू के यहाँ पूरा दिन काम किया था आठ सौ दिहाड़ी", "work", YESTERDAY, "raju", "full", 800, 0, None),
    ("Kal Pappu ke saath poora din kaam kiya tha, saadhe saat sau dihadi", "work", YESTERDAY, "pappu", "full", 750, 0, None),
    ("आज पप्पू ठेकेदार के साथ पूरा दिन काम किया, साढ़े आठ सौ दिहाड़ी, तीन सौ खर्ची", "work", TODAY, "pappu", "full", 850, 300, None),
    ("aaj Ramesh ke site pe poora din, dihadi ek hazaar", "work", TODAY, "ramesh", "full", 1000, 0, None),
    ("आज रमेश के साथ पूरा दिन काम किया १००० दिहाड़ी", "work", TODAY, "ramesh", "full", 1000, 0, None),
    ("aaj Sharma ji ke yahan poora din kaam kiya 650 dihadi", "work", TODAY, "sharma", "full", 650, 0, None),
    ("Today I worked full day with Suresh, rate 700", "work", TODAY, "suresh", "full", 700, 0, None),
    ("Worked half day with Mohan today, rate 600, advance 50", "work", TODAY, "mohan", "half", 600, 50, None),
    ("आज गुड्डू के साथ पूरा दिन, दिहाड़ी पाँच सौ, खर्ची पचास", "work", TODAY, "guddu", "full", 500, 50, None),
    ("Raju ne 500 rupaye diye", "payment", TODAY, "raju", None, None, None, 500),
    ("राजू ने पाँच सौ रुपये दिए", "payment", TODAY, "raju", None, None, None, 500),
    ("Suresh se do hazaar mile", "payment", TODAY, "suresh", None, None, None, 2000),
    ("सुरेश ने डेढ़ हज़ार रुपये दिए", "payment", TODAY, "suresh", None, None, None, 1500),
    ("Mohan ne aaj 1200 rupay de diye", "payment", TODAY, "mohan", None, None, None, 1200),
    ("Got 1000 rupees from Raju today", "payment", TODAY, "raju", None, None, None, 1000),
    ("पप्पू ने ढाई हज़ार दिए", "payment", TODAY, "pappu", None, None, None, 2500),
    ("kal Raju ne teen sau rupaye diye the", "payment", YESTERDAY, "raju", None, None, None, 300),
    ("राजू से ₹1,000 मिले", "payment", TODAY, "raju", None, None, None, 1000),
    ("aaj Raju thekedar ne paise diye 800", "payment", TODAY, "raju", None, None, None, 800),
]


# The draft may keep the name in the script it was spoken in, so either form counts as correct.
DEVANAGARI = {"raju": "राजू", "suresh": "सुरेश", "mohan": "मोहन", "pappu": "पप्पू",
              "ramesh": "रमेश", "guddu": "गुड्डू", "sharma": "शर्मा"}


def key_of(name, want):
    k = (name or "").lower().replace(" ", "")
    return want if k in (want, DEVANAGARI.get(want)) else k


def accuracy():
    S = "Read-back accuracy (typed, lane C sentences)"
    ok_n = 0
    for text, kind, date, ckey, shift, rate, adv, amount in SENTENCES:
        dev = new_dev()
        r = turn(dev, text)
        d = r.get("draft") or {}
        got_key = key_of(d.get("contractor"), ckey)
        if kind == "work":
            got = (r["state"], d.get("kind"), d.get("date"), got_key, d.get("shift"), d.get("rate"), d.get("advance") or 0)
            want = ("confirm", kind, date, ckey, shift, rate, adv)
        else:
            got = (r["state"], d.get("kind"), d.get("date"), got_key, d.get("amount"))
            want = ("confirm", kind, date, ckey, amount)
        ok = got == want
        ok_n += ok
        check(S, text, ok, "" if ok else f"want {want} got {got} | show={r['show']!r}")
    return ok_n, len(SENTENCES)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s, h = call("GET", "/api/health")
    if s != 200:
        print(f"Server not reachable at {BASE} (status {s}). Start it with: docker compose up --build")
        sys.exit(2)
    acceptance()
    failures()
    ok_n, n = accuracy()
    out = []
    for section in dict.fromkeys(r[0] for r in results):
        rows = [r for r in results if r[0] == section]
        out.append(f"\n## {section}: {sum(r[2] for r in rows)}/{len(rows)} pass\n")
        for _, name, ok, detail in rows:
            out.append(f"- {'PASS' if ok else 'FAIL'} {name}" + (f"  \n  `{detail}`" if detail and not ok else ""))
    out.append(f"\nRead-back accuracy: {ok_n}/{n} = {100 * ok_n / n:.0f}% (target 95%)")
    print(f"Server: {BASE}  health: {h}")
    print("\n".join(out))
    sys.exit(0 if all(r[2] for r in results) else 1)


if __name__ == "__main__":
    main()

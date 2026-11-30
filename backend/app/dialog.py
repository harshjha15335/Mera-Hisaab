"""Dialog: turns one utterance into one reply. Keeps the unsaved draft per device.

Nothing is saved until the worker says "sahi hai" (or taps Confirm).
"""
import datetime as dt

from . import ledger
from .parser import parse
from .text import clean_name, display_name, name_key, norm

SESSIONS: dict[str, dict] = {}
MONTHS_HI = ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर",
             "नवंबर", "दिसंबर"]
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NOT_CONFIRMED_SAY = "यह आपका अपना हिसाब है, ठेकेदार ने पक्का नहीं किया है।"
NOT_CONFIRMED_SHOW = "Yeh aapka apna hisaab hai, thekedar ne confirm nahi kiya."
MAX_RATE = 5000
EDIT_WORDS = {norm(w) for w in "badlo badalo badal badle badale badlen edit purani purana replace sudhar sudharo change".split()}
ADD_WORDS = {norm(w) for w in "jodo jod jode joro jor jore jodna add nayi naya alag new another dusri doosri".split()}


def _sess(device_id):
    return SESSIONS.setdefault(device_id, {"draft": None, "state": "idle", "missing": None,
                                           "failures": 0, "last": None})


def _resp(s, state, say, show, draft=None, missing=None, choices=None, summary=None, rows=None,
          show_form=False, ask=None):
    r = {"state": state, "say": say, "show": show, "draft": draft, "missing": missing,
         "choices": choices or [], "summary": summary, "rows": rows or [], "show_form": show_form}
    s["state"], s["missing"], s["last"], s["ask"] = state, missing, r, ask
    return r


def _date_words(iso, today):
    d = dt.date.fromisoformat(iso)
    if d == today:
        return "आज", "aaj"
    rel_hi, rel_en = "", ""
    if d == today - dt.timedelta(days=1):
        rel_hi, rel_en = " (कल)", " (kal)"
    return f"{d.day} {MONTHS_HI[d.month - 1]}{rel_hi}", f"{d.day} {MONTHS_EN[d.month - 1]}{rel_en}"


def _cap(x):
    return x[:1].upper() + x[1:]


def preview(draft):
    """Summary of THIS draft only."""
    if draft["kind"] == "work":
        e = ledger.earned(draft)
        a = draft.get("advance") or 0
        return {"contractor": draft["contractor"], "earned": e, "advances": a, "payments": 0,
                "balance": e - a}
    return {"contractor": draft["contractor"], "earned": 0, "advances": 0,
            "payments": draft["amount"], "balance": -draft["amount"]}


def _read_back(s, device_id, draft, today, note=("", "")):
    p = preview(draft)
    dhi, den = _date_words(draft["date"], today)
    later_hi = " बाद में जोड़ा गया।" if draft.get("added_later") else ""
    later_en = " Added later." if draft.get("added_later") else ""
    if draft["kind"] == "work":
        shift_hi = "पूरा दिन" if draft["shift"] == "full" else "आधा दिन"
        shift_en = "poora din" if draft["shift"] == "full" else "aadha din"
        site = f"{draft['site']}, " if draft.get("site") else ""
        say = (f"{dhi}, {draft['contractor']}, {site}{shift_hi}, रेट {draft['rate']}। "
               f"कमाए {p['earned']}, खर्ची {p['advances']}, इस एंट्री का बाकी {p['balance']}।{later_hi}{note[0]} सही है?")
        show = (f"{_cap(den)}: {draft['contractor']}, {site}{shift_en}, rate {draft['rate']}. "
                f"Kamaaye {p['earned']}, kharchi {p['advances']}, is entry ka baaki {p['balance']}."
                f"{later_en}{note[1]} Sahi hai?")
    else:
        bal = ledger.summary(device_id, draft["contractor_key"])["balance"]
        say = f"{dhi}, {draft['contractor']} से {draft['amount']} रुपये मिले।{later_hi} सही है?"
        show = f"{_cap(den)}: {draft['contractor']} se {draft['amount']} mile.{later_en} Sahi hai?"
        if draft["amount"] > bal:
            extra = draft["amount"] - max(bal, 0)
            say = f"ध्यान दें, यह बाकी {bal} से ज़्यादा है, {extra} ज़्यादा मिले। " + say
            show = f"Dhyaan dein: yeh baaki {bal} se zyada hai, {extra} extra mile. " + show
    return _resp(s, "confirm", say, show, draft=draft, summary=p)


ASK = {
    "contractor": ("किस ठेकेदार के साथ?", "Kis thekedar ke saath?"),
    "shift": ("पूरा दिन या आधा दिन?", "Poora din ya aadha din?"),
    "rate": ("आज की दिहाड़ी कितनी?", "Dihadi kitni thi?"),
    "amount": ("कितने रुपये मिले?", "Kitne rupaye mile?"),
}


def _similar(a, b):
    if a == b or min(len(a), len(b)) < 3 or abs(len(a) - len(b)) > 1:
        return False
    # one edit apart
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _next_step(s, device_id, today):
    d = s["draft"]
    known = ledger.contractors(device_id)
    if d.get("contractor_key"):
        if d["contractor_key"] in known:
            d["contractor"] = known[d["contractor_key"]]
        elif not d.get("_name_checked"):
            close = [k for k in known if _similar(k, d["contractor_key"])]
            if close:
                d["_name_checked"] = True
                old = known[close[0]]
                return _resp(s, "choose", f"{old} या नया नाम {d['contractor']}?",
                             f"{old} ya naya naam {d['contractor']}?", draft=_public(d),
                             missing="contractor",
                             choices=[{"label": old, "value": f"{old} ke saath"},
                                      {"label": f"Naya: {d['contractor']}", "value": f"{d['contractor']} ke saath"}])
    order = ["contractor", "shift", "rate"] if d["kind"] == "work" else ["contractor", "amount"]
    for f in order:
        if not d.get(f):
            hi, en = ASK[f]
            if f == "rate" and d.get("date") and d["date"] != today.isoformat():
                hi, en = "उस दिन की दिहाड़ी कितनी?", "Us din ki dihadi kitni thi?"
            return _resp(s, "need_field", hi, en, draft=_public(d), missing=f)
    if d["kind"] == "work" and not (1 <= d["rate"] <= MAX_RATE):
        bad = d.pop("rate")
        return _resp(s, "need_field", f"दिहाड़ी {bad} सही नहीं लगती। 1 से {MAX_RATE} के बीच बोलिए।",
                     f"Dihadi {bad} sahi nahi lagti. 1 se {MAX_RATE} ke beech boliye.",
                     draft=_public(d), missing="rate")
    if d["kind"] == "work":
        # Half day at an odd rate: rate // 2 would lose a rupee, so ask (CONTRACT.md rules).
        if d.get("shift") != "half" or d["rate"] % 2 == 0:
            d["amount"] = None
        elif d.get("amount") is None or not (1 <= d["amount"] <= d["rate"]):
            d["amount"] = None
            lo = d["rate"] // 2
            return _resp(s, "need_field", f"आधे दिन के कितने रुपये? {lo} या {lo + 1}?",
                         f"Aadhe din ke kitne rupaye? {lo} ya {lo + 1}?", draft=_public(d), missing="amount",
                         choices=[{"label": str(lo), "value": str(lo)},
                                  {"label": str(lo + 1), "value": str(lo + 1)}])
    if (d.get("advance") or 0) < 0 or (d.get("amount") or 0) < 0:
        return _resp(s, "error", "रकम माइनस नहीं हो सकती।", "Rakam minus nahi ho sakti.", draft=_public(d))
    note = ("", "")
    if d["kind"] == "work":
        # Second work entry for this contractor on this date: ask edit or add (CONTRACT.md rules).
        same = [e for e in ledger.work_on(device_id, d["date"]) if e["contractor_key"] == d["contractor_key"]]
        if same and not d.get("_dup"):
            old = same[-1]
            d["_old_id"] = old["id"]
            dhi, den = _date_words(d["date"], today)
            return _resp(s, "choose",
                         f"{dhi} {d['contractor']} की एंट्री पहले से है, कमाए {old['earned']}। "
                         "पुरानी बदलें या नई जोड़ें?",
                         f"{_cap(den)} {d['contractor']} ki entry pehle se hai (kamaaye {old['earned']}). "
                         "Purani badlein ya nayi jodein?",
                         draft=_public(d), ask="dup",
                         choices=[{"label": "Purani badlo", "value": "purani badlo"},
                                  {"label": "Nayi jodo", "value": "nayi jodo"}])
        if d.get("_dup") == "edit":
            note = (" पुरानी एंट्री बदल जाएगी।", " Purani entry badal jayegi.")
        elif d.get("_dup") == "add":
            note = (" यह अलग एंट्री जुड़ेगी, दिन एक ही गिना जाएगा।", " Yeh alag entry judegi, din ek hi gina jayega.")
    return _read_back(s, device_id, _public(d), today, note)


def _public(d):
    return {k: d.get(k) for k in ("kind", "date", "contractor", "contractor_key", "site", "shift", "rate",
                                  "advance", "amount", "added_later")}


def _apply(d, fields, today):
    if any(fields.get(k) not in (None, "", d.get(k)) for k in ("date", "contractor_key")):
        d.pop("_dup", None)      # a different date or contractor: check for a same-date entry again
        d.pop("_old_id", None)
    for k in ("date", "contractor", "contractor_key", "site", "shift", "rate", "advance", "amount"):
        if fields.get(k) not in (None, ""):
            d[k] = fields[k]
    if d.get("date"):
        d["added_later"] = d["date"] < today.isoformat()


def _new_draft(device_id, kind, p, today):
    f = p["fields"]
    d = {"kind": kind, "date": today.isoformat(), "advance": 0, "added_later": False}
    if p["backfill"]:
        last = ledger.last_work(device_id, f.get("contractor_key")) or ledger.last_work(device_id)
        if last:
            for k in ("contractor", "contractor_key", "site", "shift", "rate"):
                d[k] = last[k]
    _apply(d, f, today)
    return d


def _save(s, device_id, today):
    d = _public(s["draft"])
    if s["draft"].get("_dup") == "edit" and s["draft"].get("_old_id"):
        ledger.replace(device_id, s["draft"]["_old_id"], d)
    else:
        ledger.add(device_id, d)
    s["draft"] = None
    tot = ledger.summary(device_id, d["contractor_key"])
    say = f"सेव हो गया। {d['contractor']} का कुल बाकी {tot['balance']}।"
    show = f"Save ho gaya. {d['contractor']} ka kul baaki {tot['balance']}. ({NOT_CONFIRMED_SHOW})"
    return _resp(s, "saved", say, show, draft=d, summary=tot)


def _balance(s, device_id, key, today):
    known = ledger.contractors(device_id)
    if not known:
        return _resp(s, "answer", "अभी कोई एंट्री नहीं है।", "Abhi koi entry nahi hai.")
    if key and key not in known:
        name = display_name(key)
        return _resp(s, "answer", f"{name} की कोई एंट्री नहीं मिली।", f"{name} ki koi entry nahi mili.")
    if key or len(known) == 1:
        key = key or next(iter(known))
        t = ledger.summary(device_id, key)
        say = (f"{t['contractor']} से कुल बाकी {t['balance']}। कमाए {t['earned']}, खर्ची {t['advances']}, "
               f"मिले {t['payments']}। {NOT_CONFIRMED_SAY}")
        show = (f"{t['contractor']} se kul baaki {t['balance']}. Kamaaye {t['earned']}, kharchi "
                f"{t['advances']}, mile {t['payments']}. {NOT_CONFIRMED_SHOW}")
        return _resp(s, "answer", say, show, summary=t)
    rows, total, parts_hi, parts_en = [], 0, [], []
    for k, name in known.items():
        t = ledger.summary(device_id, k)
        total += t["balance"]
        rows.append({"date": None, "contractor": name, "site": None, "kind": "total", "shift": None,
                     "earned": t["earned"], "advance": t["advances"], "payment": t["payments"],
                     "balance": t["balance"], "added_later": False})
        parts_hi.append(f"{name} से {t['balance']}")
        parts_en.append(f"{name} se {t['balance']}")
    say = "बाकी: " + ", ".join(parts_hi) + f"। कुल {total}। {NOT_CONFIRMED_SAY}"
    show = "Baaki: " + ", ".join(parts_en) + f". Kul {total}. {NOT_CONFIRMED_SHOW}"
    return _resp(s, "answer", say, show, rows=rows,
                 summary={"contractor": None, "earned": sum(r["earned"] for r in rows),
                          "advances": sum(r["advance"] for r in rows),
                          "payments": sum(r["payment"] for r in rows), "balance": total})


def _statement(s, device_id, key, today):
    known = ledger.contractors(device_id)
    if not known:
        return _resp(s, "answer", "अभी कोई एंट्री नहीं है।", "Abhi koi entry nahi hai.")
    if not key and len(known) == 1:
        key = next(iter(known))
    if not key:
        return _resp(s, "choose", "किसका हिसाब सुनाऊँ?", "Kiska hisaab sunaun?",
                     choices=[{"label": n, "value": f"{n} ka poora hisaab sunao"} for n in known.values()])
    rows = ledger.statement(device_id, key)
    if not rows:
        return _resp(s, "answer", "कोई एंट्री नहीं मिली।", "Koi entry nahi mili.")
    t = ledger.summary(device_id, key)
    parts_hi, parts_en = [], []
    for r in rows[-10:]:
        dhi, den = _date_words(r["date"], today)
        if r["kind"] == "work":
            sh = "पूरा दिन" if r["shift"] == "full" else "आधा दिन"
            parts_hi.append(f"{dhi}: {sh}, कमाए {r['earned']}" + (f", खर्ची {r['advance']}" if r["advance"] else ""))
            parts_en.append(f"{_cap(den)}: {'poora' if r['shift'] == 'full' else 'aadha'} din, {r['earned']}"
                            + (f", kharchi {r['advance']}" if r["advance"] else ""))
        else:
            parts_hi.append(f"{dhi}: {r['payment']} मिले")
            parts_en.append(f"{_cap(den)}: {r['payment']} mile")
    days = sum(1 for r in rows if r["kind"] == "work")
    say = (f"{t['contractor']} का हिसाब। " + "। ".join(parts_hi) +
           f"। कुल {days} एंट्री, कुल बाकी {t['balance']}। {NOT_CONFIRMED_SAY}")
    show = (f"{t['contractor']} ka hisaab. " + ". ".join(parts_en) +
            f". Kul baaki {t['balance']}. {NOT_CONFIRMED_SHOW}")
    return _resp(s, "answer", say, show, summary=t, rows=rows)


def _daycount(s, device_id, today):
    c = ledger.day_count(device_id, today)
    full_hi, full_en = ("पूरा", "poora") if c["full"] == 1 else ("पूरे", "poore")
    half_hi, half_en = ("आधा", "aadha") if c["half"] == 1 else ("आधे", "aadhe")
    say = f"पिछले 365 दिन में {c['full']} {full_hi} दिन और {c['half']} {half_hi} दिन का काम लिखा है।"
    show = f"Pichhle 365 din mein {c['full']} {full_en} din aur {c['half']} {half_en} din ka kaam likha hai."
    return _resp(s, "answer", say, show, summary=None)


def _fail(s):
    s["failures"] += 1
    form = s["failures"] >= 2
    was_confirming = s["state"] == "confirm" and s["draft"] is not None
    say = "साफ़ सुनाई नहीं दिया। दोबारा बोलिए।" + (" या नीचे फॉर्म भरिए।" if form else "")
    show = "Saaf sunai nahi diya. Dobara boliye." + (" Ya neeche form bhariye." if form else "")
    r = _resp(s, "error", say, show, draft=_public(s["draft"]) if s["draft"] else None,
              missing=s["missing"], show_form=form)
    if was_confirming:
        s["state"] = "confirm"     # unclear speech at read-back: nothing saved, the next "sahi hai" still saves
    return r


def _from_form(fields, today):
    d = {"kind": fields.get("kind") or "work", "date": fields.get("date") or today.isoformat(),
         "advance": 0, "added_later": False}
    name = clean_name(fields.get("contractor"))
    if name:
        d["contractor"], d["contractor_key"] = display_name(name), name_key(name)
    if clean_name(fields.get("site")):
        d["site"] = clean_name(fields["site"])
    if fields.get("shift") in ("full", "half"):
        d["shift"] = fields["shift"]
    for k in ("rate", "advance", "amount"):
        if fields.get(k) not in (None, ""):
            try:
                d[k] = int(fields[k])
            except (TypeError, ValueError):
                pass
    d["added_later"] = d["date"] < today.isoformat()
    return d


def handle(req: dict) -> dict:
    device_id = req["device_id"]
    s = _sess(device_id)
    try:
        today = dt.date.fromisoformat(req.get("today") or "")
    except ValueError:
        today = dt.date.today()
    action = req.get("action")

    if action == "repeat":
        return s["last"] or _resp(s, "idle", "माइक दबाइए और बोलिए।", "Mic dabaiye aur boliye.")
    if action == "cancel":
        s["draft"] = None
        return _resp(s, "idle", "ठीक है, कुछ सेव नहीं हुआ।", "Theek hai, kuch save nahi hua.")
    if action == "confirm":
        if s["draft"] and s["state"] == "confirm":
            s["failures"] = 0
            return _save(s, device_id, today)
        return _resp(s, "idle", "अभी सेव करने को कुछ नहीं है।", "Abhi save karne ko kuch nahi hai.")
    if action == "fail":
        return _fail(s)
    if req.get("source") == "tap" and req.get("fields"):
        s["failures"] = 0
        s["draft"] = _from_form(req["fields"], today)
        return _next_step(s, device_id, today)

    texts = [t for t in [req.get("text") or ""] + list(req.get("alternatives") or []) if t.strip()]
    if s.get("ask") == "dup" and s["draft"]:
        words = {norm(w) for t in texts for w in t.split()}
        if words & EDIT_WORDS or words & ADD_WORDS:
            s["failures"] = 0
            s["draft"]["_dup"] = "edit" if words & EDIT_WORDS else "add"
            return _next_step(s, device_id, today)
    p = None
    for t in texts:
        cand = parse(t, today, expecting=s["missing"])
        if cand["intent"] != "unknown":
            p = cand
            break
    if p is None:
        return _fail(s)
    s["failures"] = 0
    intent, f = p["intent"], p["fields"]
    d = s["draft"]

    if intent == "cancel":
        s["draft"] = None
        return _resp(s, "idle", "ठीक है, कुछ सेव नहीं हुआ।", "Theek hai, kuch save nahi hua.")
    if intent == "repeat":
        return s["last"] or _resp(s, "idle", "माइक दबाइए और बोलिए।", "Mic dabaiye aur boliye.")
    if intent == "confirm":
        if d and s["state"] == "confirm":
            return _save(s, device_id, today)
        if d:
            return _next_step(s, device_id, today)
        return _resp(s, "idle", "अभी सेव करने को कुछ नहीं है।", "Abhi save karne ko kuch nahi hai.")
    if intent == "negate" and d:
        return _resp(s, "need_field", "क्या बदलना है? जैसे, खर्ची तीन सौ थी।",
                     "Kya badalna hai? Jaise: 'kharchi teen sau thi'.", draft=_public(d), missing=None)
    if intent == "balance":
        return _balance(s, device_id, f.get("contractor_key"), today)
    if intent == "statement":
        return _statement(s, device_id, f.get("contractor_key"), today)
    if intent == "daycount":
        return _daycount(s, device_id, today)

    # A correction or an answer to our question goes into the open draft.
    # "Raju ne 500 advance diya" while a work entry is open: that is the kharchi of this work day.
    advance_into_work = d is not None and d["kind"] == "work" and p.get("advance_word") \
        and intent in ("payment", "payment_unclear") and f.get("contractor_key") in (None, d.get("contractor_key"))
    if advance_into_work and "amount" in f and "advance" not in f:
        f["advance"] = f.pop("amount")
    correcting = d is not None and (
        advance_into_work or intent == "fields" or p.get("negated") or s["state"] in ("need_field", "choose")
        or (intent == d["kind"] and "date" not in f and not p["date_unclear"]
            and f.get("contractor_key") in (None, d.get("contractor_key"))))
    if correcting:
        un = list(p["untagged"])
        if d["kind"] == "payment" and un and "amount" not in f:
            f["amount"] = un.pop(0)
        if d["kind"] == "work":
            if s["missing"] == "amount":          # answering "aadhe din ke kitne?"
                if "amount" not in f and un:
                    f["amount"] = un.pop(0)
            elif "amount" in f:                   # "aath sau mile" while a rate is asked
                un.insert(0, f.pop("amount"))
        if d["kind"] == "work" and un:
            if s["missing"] == "rate" and "rate" not in f:
                f["rate"] = un.pop(0)
            elif s["missing"] in ("contractor", "shift") and "rate" not in f and "advance" not in f \
                    and not d.get("rate") and un[0] >= 50:
                f["rate"] = un.pop(0)      # "Raju, aath sau" while we asked the contractor: keep the rate
            elif s["missing"] in (None, "contractor", "shift") and "rate" not in f and "advance" not in f:
                _apply(d, f, today)        # keep whatever else was answered, then ask about the number
                v = un.pop(0)
                return _resp(s, "choose", f"{v} दिहाड़ी है या खर्ची?", f"{v} dihadi hai ya kharchi?",
                             draft=_public(d), choices=[{"label": f"Dihadi {v}", "value": f"dihadi {v}"},
                                                        {"label": f"Kharchi {v}", "value": f"kharchi {v}"}])
        if p["date_unclear"] and "date" not in f:
            return _ask_date(s, d, today)
        _apply(d, f, today)
        return _next_step(s, device_id, today)

    if intent in ("work", "payment", "payment_unclear", "fields"):
        kind = "payment" if intent.startswith("payment") else "work"
        if intent == "fields" and not ({"rate", "shift", "advance"} & set(f)):
            if not f.get("contractor"):
                return _fail(s)
        d = s["draft"] = _new_draft(device_id, kind, p, today)
        if kind == "payment" and "amount" not in d and p["untagged"]:
            d["amount"] = max(p["untagged"])
        if p["date_unclear"] and "date" not in f:
            return _ask_date(s, d, today)
        return _next_step(s, device_id, today)

    return _fail(s)


def _ask_date(s, d, today):
    y = today - dt.timedelta(days=1)
    return _resp(s, "choose", f"कल मतलब {y.day} {MONTHS_HI[y.month - 1]}?",
                 f"Kal matlab {y.day} {MONTHS_EN[y.month - 1]}?", draft=_public(d),
                 choices=[{"label": f"Haan, {y.day} {MONTHS_EN[y.month - 1]}", "value": "kal tha"},
                          {"label": "Nahi, aaj", "value": "aaj"}])


def reset(device_id=None):
    if device_id:
        SESSIONS.pop(device_id, None)
    else:
        SESSIONS.clear()

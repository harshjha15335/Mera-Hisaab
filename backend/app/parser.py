"""Rules parser: one utterance in, intent and fields out. No database access.

Understands Hinglish (Roman), Hindi (Devanagari), English, digits and spoken number words.
"""
import datetime as dt
import re

from .text import display_name, find_numbers, name_key, norm, tokenize


def _n(words):
    return {norm(w) for w in words.split()}


CONFIRM = _n("sahi sahee haan han ha haa yes yeah theek thik ok okay save correct bilkul right done")
NEGATE = _n("nahi nahin nai nahee na no galat wrong")
CANCEL = _n("cancel radd chhodo chodo hatao rehne rahne band stop")
REPEAT = _n("repeat dobara dubara again")
BALANCE = _n("baki baqi bakaya balance owe owes owed remaining pending")
HISAB = _n("hisab hisaab hisaabkitaab statement")
TELL = _n("sunao batao dikhao bolo pura sara poora saara full")
PAY_VERB = _n("diye diya die dia de mile mila mil paid pay payment gave received got chukaya diyaa")
WORK = _n("kaam kam dihadi dihari shift worked work majduri mazduri mazdoori majdoori")
ADVANCE = _n("kharchi kharcha kharchee advance advans edvans edavans adavans udhar udhaar peshgi pesgi")
RATE = _n("dihadi dihari rate roz rozana daily majduri mazduri mazdoori majdoori wage wages")
# Words allowed around a yes. A sentence confirms only if EVERY word is a yes-word or one of these,
# so "haan woh dekho gaadi aa rahi hai" (noise picked up by the mic) never saves an entry.
CONFIRM_OK = _n("hai he h ji jee bhai bhaiya sir sahab saheb karo kar do dijiye please ekdum sab to toh "
                "ho gaya hain bas")
FILLER = _n("rupaye rupaiye rupay rupees rupee rs ka ki ke ko mila mile tha thi the hai rupaya diya diye per ek")
FULL = _n("pura pure puri poora poore full")
HALF = _n("adha adhe adhi aadha aadhe aadhi half")
PAST = _n("tha thi the kiya kia kari kiye mila mile diye diya did worked was were had got")
TODAY = _n("aaj aj today")
YESTERDAY = _n("kal yesterday")
DAY_BEFORE = _n("parson parso parason parasom parsom parsun")
TARIKH = _n("tarikh tareekh tarik date")
CONTRACTOR_MARK = _n("thekedar thekedaar thekedaar contractor")
HONORIFIC = _n("bhai ji sahab saheb seth sir babu bhaiya")
AFTER_KE = _n("sath saath yahan yaha yahaan pas paas liye site sait said")   # "Ramesh ke site pe"
POSTPOS = _n("ne se ka ki ko")
EN_BEFORE = _n("with for from by")
SITE_WORD = _n("sector sektar site sait said phase block blok plot gali tower mall colony nagar vihar")
GENERIC_SITE = _n("site sait said")   # "साइड" is how speech often writes "site"
SITE_POST = _n("mein men me main par pe")
STOP = _n(
    "aaj aj kal parson maine main mai mein men me hum ham hamne mujhe mera meri mere usne unhone uska "
    "kaam kam din sector site kitna kitne kitani kitana total sab sabka contractor thekedar sahi nahi "
    "poora pura aadha adha full half day rate dihadi kharchi advance ne se ka ki ko ke the tha thi hai "
    "bhi aur and i we he she it the a an is was my me to of in at on today yesterday payment balance "
    "baki hisab kiya kia diya diye mila mile rupaye rs paise paisa jo ek wala wale vala kaun kis ye yeh "
    "vo wo usse unse sath saath yahan pas liye kya kab sait said"
)


def _dates(today: dt.date):
    return today, today - dt.timedelta(days=1), today - dt.timedelta(days=2)


def _contractor(raw, toks, used):
    """Find the contractor's name. Returns (index, raw word) or (None, None)."""

    def ok(i):
        return 0 <= i < len(toks) and i not in used and toks[i] not in STOP and \
            toks[i] not in HONORIFIC and not toks[i].isdigit() and not find_numbers([toks[i]])

    def back(i):
        j = i - 1
        while j >= 0 and toks[j] in HONORIFIC:
            j -= 1
        return j

    for i, t in enumerate(toks):
        if t in CONTRACTOR_MARK and ok(back(i)):
            return back(i), raw[back(i)]
    for i, t in enumerate(toks):
        if t == "ke" and i + 1 < len(toks) and toks[i + 1] in AFTER_KE and ok(back(i)):
            return back(i), raw[back(i)]
    for i, t in enumerate(toks):
        if t in EN_BEFORE and ok(i + 1):
            return i + 1, raw[i + 1]
    for i, t in enumerate(toks):
        if t in POSTPOS and ok(back(i)):
            return back(i), raw[back(i)]
    # English "Raju paid me 500"
    for i, t in enumerate(toks):
        if t in {"paid", "gave"} and ok(i - 1):
            return i - 1, raw[i - 1]
    return None, None


def _site(raw, toks, used):
    """Find the site. Returns (set of indexes, display text) or (set(), None)."""
    for i, t in enumerate(toks):
        if t in SITE_WORD and i not in used:
            idx = [i]
            if i + 1 < len(toks) and (toks[i + 1].isdigit() or re.fullmatch(r"[a-z]\d*", toks[i + 1])):
                idx.append(i + 1)
            elif i + 1 < len(toks) and (i + 1) not in used and find_numbers([toks[i + 1]]) \
                    and find_numbers([toks[i + 1]])[0][0] < 100:
                # "सेक्टर चौदह" -> "Sector 14"
                return {i, i + 1}, f"{display_name(raw[i])} {find_numbers([toks[i + 1]])[0][0]}"
            if i > 0 and toks[i - 1] not in STOP and toks[i - 1] not in SITE_POST and (i - 1) not in used \
                    and not toks[i - 1].isdigit() and len(idx) == 1:
                idx.insert(0, i - 1)      # "DLF phase", "Rohini sector"
            if idx == [i] and t in GENERIC_SITE:
                continue                  # a bare "site" names no place: "Ramesh ke site pe"
            return set(idx), display_name(" ".join(raw[k] for k in idx))
    for i, t in enumerate(toks):
        if t in SITE_POST or (t == "at" and i + 1 < len(toks)):
            if t == "at":
                idx = [k for k in (i + 1, i + 2) if k < len(toks) and toks[k] not in STOP and k not in used]
                idx = idx[:1] if len(idx) == 2 and not toks[idx[1]].isdigit() else idx
            else:
                idx = []
                k = i - 1
                while k >= 0 and len(idx) < 2 and toks[k] not in STOP and toks[k] not in PAY_VERB and k not in used:
                    idx.insert(0, k)
                    k -= 1
            idx = [k for k in idx if not (find_numbers([toks[k]]) and not toks[k].isdigit())]
            if idx and not all(toks[k].isdigit() for k in idx):
                return set(idx), display_name(" ".join(raw[k] for k in idx))
    return set(), None


def _assign_amounts(toks, nums):
    """Tag numbers as rate or advance by the keyword next to them."""
    tagged, untagged = {}, []
    kw_pos = [i for i, t in enumerate(toks) if t in RATE or t in ADVANCE]
    keywords_first = bool(kw_pos and nums and kw_pos[0] < nums[0][1])

    def look(start, end, step):
        k, seen = (end if step > 0 else start - 1), 0
        while 0 <= k < len(toks) and seen < 3:
            t = toks[k]
            if t in ADVANCE:
                return "advance"
            if t in RATE:
                return "rate"
            if t not in FILLER:
                seen += 1
            k += step
        return None

    for v, s, e in nums:
        order = (-1, 1) if keywords_first else (1, -1)
        tag = look(s, e, order[0]) or look(s, e, order[1])
        if tag and tag not in tagged:
            tagged[tag] = v
        else:
            untagged.append(v)
    return tagged, untagged


def has_any(toks, words):
    return any(t in words for t in toks)


def parse(text: str, today: dt.date, expecting: str | None = None) -> dict:
    raw, toks = tokenize(text or "")
    tset = set(toks)
    t_today, t_yest, t_before = _dates(today)
    out = {"intent": "unknown", "fields": {}, "untagged": [], "date_unclear": False, "backfill": False,
           "advance_word": False, "raw": text}
    if not toks:
        return out
    out["advance_word"] = bool(tset & ADVANCE)
    only_confirm = bool(tset & CONFIRM) and tset <= (CONFIRM | CONFIRM_OK) and not tset & NEGATE
    f = out["fields"]

    # simple replies
    short = len(toks) <= 4
    if tset & CANCEL or "rehne do" in " ".join(toks) or "rahne do" in " ".join(toks):
        out["intent"] = "cancel"
        return out
    if tset & REPEAT or ("phir" in tset and "se" in tset) or ("fir" in tset and "se" in tset):
        if short:
            out["intent"] = "repeat"
            return out

    used = set()
    # dates: "27 tarikh"
    date = None
    for i, t in enumerate(toks):
        if t in TARIKH and i > 0:
            n = find_numbers(toks[max(0, i - 2):i])
            if n and 1 <= n[-1][0] <= 31:
                day = n[-1][0]
                d = today.replace(day=min(day, 28)) if day > 28 else today.replace(day=day)
                if day > today.day:
                    prev = (today.replace(day=1) - dt.timedelta(days=1))
                    d = prev.replace(day=min(day, prev.day))
                date = d
                used |= set(range(max(0, i - 2), i + 1))
    past = bool(tset & PAST)
    if date is None:
        if tset & TODAY:
            date = t_today
        elif tset & DAY_BEFORE:
            date = t_before
        elif tset & YESTERDAY:
            if past:
                date = t_yest
            else:
                out["date_unclear"] = True
    if date:
        f["date"] = date.isoformat()
    if "bhi" in tset and (tset & YESTERDAY or tset & DAY_BEFORE or date and date < today):
        out["backfill"] = True

    # site before contractor so "Sector 14" is not read as a name or an amount
    site_idx, site = _site(raw, toks, used)
    if site:
        f["site"] = site
        used |= site_idx
    ci, craw = _contractor(raw, toks, used)
    if craw:
        f["contractor"] = display_name(craw)
        f["contractor_key"] = name_key(craw)
        used.add(ci)
    if expecting == "contractor" and not craw:
        cand = [i for i, t in enumerate(toks) if t not in STOP and t not in HONORIFIC and i not in used
                and not find_numbers([t])]
        if len(cand) >= 1 and len(toks) <= 3:
            f["contractor"] = display_name(raw[cand[0]])
            f["contractor_key"] = name_key(raw[cand[0]])

    joined = " " + " ".join(toks) + " "
    if tset & FULL or " din bhar " in joined or " full day " in joined:
        f["shift"] = "full"
    if tset & HALF:
        f["shift"] = "half"

    nums = [n for n in find_numbers(toks, skip=used)]
    tagged, untagged = _assign_amounts(toks, nums)
    f.update(tagged)
    out["untagged"] = untagged
    # "kharchi nahi mili", "kharchi kuch nahi": the advance was zero
    if tset & ADVANCE and "advance" not in f and (tset & NEGATE or "kuch" in tset or "koi" in tset):
        f["advance"] = 0

    # intent
    if tset & HISAB and (tset & TELL or "statement" in tset):
        out["intent"] = "statement"
    elif ("kitne" in tset or "kitane" in tset or "how" in tset) and ("din" in tset or "days" in tset) \
            and not nums:
        out["intent"] = "daycount"
    elif tset & BALANCE and not tagged:
        out["intent"] = "balance"
    elif tset & PAY_VERB and not (tset & WORK) and "shift" not in f and "rate" not in tagged:
        out["intent"] = "payment" if (nums or expecting == "amount") else "payment_unclear"
        amount = tagged.get("advance") or (max(untagged) if untagged else None)
        if amount is not None:
            f["amount"] = amount
        f.pop("advance", None)
    elif tset & WORK or "shift" in f or "rate" in tagged or out["backfill"]:
        out["intent"] = "work"
        if "rate" not in f:
            big = [v for v in untagged if v >= 50]
            if big:
                f["rate"] = big[0]
                untagged.remove(big[0])
    elif short and tset & NEGATE and not f:
        out["intent"] = "negate"
    elif only_confirm:
        out["intent"] = "confirm"
    elif f or untagged:
        out["intent"] = "fields"     # e.g. "nahi, kharchi teen sau tha" or just "aath sau"
    if tset & NEGATE and out["intent"] in ("work", "fields", "payment"):
        out["negated"] = True
    if out["intent"] == "unknown" and only_confirm:
        out["intent"] = "confirm"
    return out

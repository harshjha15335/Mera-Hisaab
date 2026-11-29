"""Text helpers: tokenising, Devanagari to Roman, and spoken numbers to integers.

Everything here is plain rules, no AI model, so it works offline and is easy to test.
"""
import re

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# --- Devanagari to Roman (simple, good enough for names and keys) ---
_VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai",
           "ओ": "o", "औ": "au", "ऋ": "ri"}
_MATRAS = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "े": "e", "ै": "ai", "ो": "o",
           "ौ": "au", "ृ": "ri", "ॉ": "o", "ॅ": "e"}
_CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j",
         "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t",
         "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh",
         "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s",
         "ह": "h", "क़": "q", "ख़": "kh", "ग़": "g", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f"}
_NUKTA, _VIRAMA = "़", "्"
_SIGNS = {"ं": "n", "ँ": "n", "ः": "h"}


def deva_to_roman(word: str) -> str:
    out, i, chars = [], 0, list(word)
    while i < len(chars):
        c = chars[i]
        if i + 1 < len(chars) and chars[i + 1] == _NUKTA:
            c += _NUKTA
            i += 1
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if c in _CONS:
            out.append(_CONS[c])
            if nxt in _MATRAS:
                out.append(_MATRAS[nxt])
                i += 1
            elif nxt == _VIRAMA:
                i += 1
            elif nxt and (nxt in _CONS or nxt in _SIGNS):
                out.append("a")
            # word end: no inherent "a" (राम -> ram)
        elif c in _VOWELS:
            out.append(_VOWELS[c])
        elif c in _SIGNS:
            out.append(_SIGNS[c])
        else:
            out.append(c)
        i += 1
    return "".join(out)


def has_deva(s: str) -> bool:
    return bool(re.search(r"[ऀ-ॿ]", s))


def romanize(s: str) -> str:
    """Lower-case Roman form of any text (Devanagari words are transliterated)."""
    s = s.translate(DEV_DIGITS)
    return " ".join(deva_to_roman(w) if has_deva(w) else w for w in s.split()).lower()


def norm(word: str) -> str:
    """Canonical spelling of one word, so Hinglish spelling variants and Devanagari match.

    poora / pura / पूरा -> "pura", baaki / बाकी -> "baki", hazaar / हज़ार -> "hazar".
    """
    w = romanize(word)
    w = re.sub(r"[^a-z0-9]", "", w)
    for a, b in (("aa", "a"), ("ee", "i"), ("oo", "u"), ("w", "v"), ("ph", "f")):
        w = w.replace(a, b)
    w = re.sub(r"([a-z])\1+", r"\1", w)
    return w


def name_key(name: str) -> str:
    """Key so that राजू, Raju and Raaju match (z and j are treated alike)."""
    return "".join(norm(w) for w in name.split()).replace("z", "j")


def clean_name(name: str) -> str:
    """Keep only letters (any script), digits and spaces: "<b>Raju</b>" -> "Raju"."""
    name = re.sub(r"<[^>]*>", " ", str(name or ""))
    kept = "".join(c if c.isalnum() or "\u0900" <= c <= "\u097f" else " " for c in name)
    return " ".join(kept.split())


def display_name(name: str) -> str:
    """Roman display form: राजू -> Raju, sector 14 -> Sector 14."""
    out = []
    for w in clean_name(name).translate(DEV_DIGITS).split():
        if has_deva(w):
            w = deva_to_roman(w)
            for a, b in (("aa", "a"), ("ee", "i"), ("oo", "u")):
                w = w.replace(a, b)
            w = {"sektar": "sector", "sekatar": "sector", "fej": "phase", "blok": "block"}.get(w, w)
        out.append(w if w.isdigit() else w.capitalize())
    return " ".join(out)


def tokenize(text: str):
    """Split text into (raw words, normalised words). Commas inside numbers (1,000) are removed."""
    t = re.sub(r"<[^>]*>", " ", text).translate(DEV_DIGITS)
    t = re.sub(r"(\d),(\d)", r"\1\2", t)
    t = t.replace("₹", " ").replace("/-", " ")
    t = re.sub(r"(\d)([a-zA-Z\u0900-\u097F])", r"\1 \2", t)
    t = re.sub(r"[।,.!?;:\"'()\-<>/\\&=#%*@$^_{}\[\]|~`+]", " ", t)
    raw = t.split()
    return raw, [norm(w) for w in raw]


# --- Spoken numbers ---
SMALL = {
    # Hinglish (Roman) and transliterated Devanagari spellings
    "zero": 0, "shunya": 0, "shuny": 0, "sunya": 0, "sifar": 0, "nil": 0,
    "ek": 1, "do": 2, "teen": 3, "tin": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5,
    "paanc": 5, "paach": 5, "chhe": 6, "chhah": 6, "chah": 6, "che": 6, "chhay": 6, "saat": 7,
    "sat": 7, "aath": 8, "ath": 8, "nau": 9, "no": None, "das": 10, "dus": 10,
    "gyarah": 11, "barah": 12, "baarah": 12, "pandrah": 15, "bees": 20, "bis": 20,
    "pachchees": 25, "pachees": 25, "tees": 30, "chalees": 40, "chalis": 40, "pachaas": 50,
    "pachas": 50, "sattar": 70, "assi": 80, "nabbe": 90,
    "dedh": 1.5, "derh": 1.5, "dhai": 2.5, "dhaai": 2.5, "dhaee": 2.5, "dhaaee": 2.5,
    # English
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20,
    "twentyfive": 25, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}
SMALL = {k: v for k, v in SMALL.items() if v is not None}

# 11 to 99, as "word value" pairs, in Devanagari and common Roman spellings.
# 60 is left out on purpose: साठ (60) and साथ ("with") romanize the same, and "saath sau" means 700.
NUMBER_WORDS_DEVA = """
ग्यारह 11 बारह 12 तेरह 13 चौदह 14 पंद्रह 15 पन्द्रह 15 सोलह 16 सत्रह 17 अठारह 18 उन्नीस 19 बीस 20
इक्कीस 21 बाईस 22 तेईस 23 चौबीस 24 पच्चीस 25 छब्बीस 26 सत्ताईस 27 अट्ठाईस 28 उनतीस 29 तीस 30
इकतीस 31 बत्तीस 32 तैंतीस 33 चौंतीस 34 पैंतीस 35 छत्तीस 36 सैंतीस 37 अड़तीस 38 उनतालीस 39 चालीस 40
इकतालीस 41 बयालीस 42 तैंतालीस 43 चवालीस 44 पैंतालीस 45 छियालीस 46 सैंतालीस 47 अड़तालीस 48 उनचास 49 पचास 50
इक्यावन 51 बावन 52 तिरपन 53 चौवन 54 पचपन 55 छप्पन 56 सत्तावन 57 अट्ठावन 58 उनसठ 59
इकसठ 61 बासठ 62 तिरसठ 63 चौंसठ 64 पैंसठ 65 छियासठ 66 सड़सठ 67 अड़सठ 68 उनहत्तर 69 सत्तर 70
इकहत्तर 71 बहत्तर 72 तिहत्तर 73 चौहत्तर 74 पचहत्तर 75 छिहत्तर 76 सतहत्तर 77 अठहत्तर 78 उन्यासी 79 अस्सी 80
इक्यासी 81 बयासी 82 तिरासी 83 चौरासी 84 पचासी 85 छियासी 86 सत्तासी 87 अट्ठासी 88 नवासी 89 नब्बे 90
इक्यानवे 91 बानवे 92 तिरानवे 93 चौरानवे 94 पचानवे 95 छियानवे 96 सत्तानवे 97 अट्ठानवे 98 निन्यानवे 99
"""
NUMBER_WORDS_ROMAN = """
gyarah 11 gyara 11 barah 12 bara 12 terah 13 tera 13 chaudah 14 chauda 14 chodah 14 pandrah 15 pandra 15
solah 16 sola 16 satrah 17 satra 17 atharah 18 athara 18 unnis 19 unees 19 bees 20 ikkis 21 ikkees 21 bais 22 baees 22
teis 23 tees 30 chaubis 24 chaubees 24 pachchis 25 pachis 25 pachees 25 chhabbis 26 chhabbees 26 sattais 27 sattaees 27
atthais 28 athais 28 untis 29 untees 29 iktis 31 battis 32 battees 32 taintis 33 chautis 34 chauntis 34 paintis 35
chhattis 36 saintis 37 adtis 38 artis 38 untalis 39 chalis 40 chalees 40 iktalis 41 bayalis 42 taintalis 43 chavalis 44
paintalis 45 chhiyalis 46 saintalis 47 adtalis 48 artalis 48 unchas 49 pachas 50 pachaas 50 ikyavan 51 ikyawan 51
bavan 52 baawan 52 tirpan 53 chauvan 54 chauwan 54 pachpan 55 chhappan 56 sattavan 57 sattawan 57 atthavan 58 unsath 59
iksath 61 basath 62 tirsath 63 chausath 64 painsath 65 chhiyasath 66 sadsath 67 adsath 68 arsath 68 unhattar 69
sattar 70 ikhattar 71 bahattar 72 tihattar 73 chauhattar 74 pachhattar 75 pachattar 75 chhihattar 76 sathattar 77
athhattar 78 unyasi 79 assi 80 ikyasi 81 bayasi 82 tirasi 83 chaurasi 84 pachasi 85 chhiyasi 86 sattasi 87 atthasi 88
navasi 89 nabbe 90 ikyanve 91 banve 92 tiranve 93 chauranve 94 pachanve 95 chhiyanve 96 sattanve 97 atthanve 98 ninyanve 99
"""
for _table in (NUMBER_WORDS_DEVA, NUMBER_WORDS_ROMAN):
    _t = _table.split()
    for _w, _v in zip(_t[::2], _t[1::2]):
        SMALL.setdefault(_w, int(_v))
HUNDRED = {"sau", "hundred"}
THOUSAND = {"hazaar", "hazar", "hajar", "hajaar", "hazzar", "thousand", "hjar"}
HALF_MORE = {"saadhe", "sadhe", "saade", "sade", "saarhe", "sarhe"}     # +0.5 of the next unit
QUARTER_MORE = {"sava", "savaa", "sawa"}               # +0.25
QUARTER_LESS = {"paune", "pone"}                       # -0.25
SMALL = {norm(k): v for k, v in SMALL.items()}
HUNDRED = {norm(k) for k in HUNDRED}
THOUSAND = {norm(k) for k in THOUSAND}
HALF_MORE = {norm(k) for k in HALF_MORE}
QUARTER_MORE = {norm(k) for k in QUARTER_MORE}
QUARTER_LESS = {norm(k) for k in QUARTER_LESS}
# "saath" usually means "with"; it is 7 only before sau/hazaar ("saath sau").
UNIT_ONLY = {"sath": 7}


def _is_num_token(tok, nxt):
    if re.fullmatch(r"\d+", tok):
        return True
    if tok in SMALL or tok in HUNDRED or tok in THOUSAND:
        return True
    if tok in HALF_MORE | QUARTER_MORE | QUARTER_LESS:
        return nxt is not None and (nxt in SMALL or re.fullmatch(r"\d+", nxt or "") is not None)
    if tok in UNIT_ONLY:
        return nxt in HUNDRED or nxt in THOUSAND
    return False


def _value(run: list[str]) -> int | None:
    total, current, mod = 0.0, 0.0, 0.0
    seen_any = False
    for tok in run:
        if re.fullmatch(r"\d+", tok):
            current += int(tok)
            seen_any = True
        elif tok in SMALL:
            current += SMALL[tok] + mod
            mod = 0.0
            seen_any = True
        elif tok in UNIT_ONLY:
            current += UNIT_ONLY[tok]
            seen_any = True
        elif tok in HALF_MORE:
            mod = 0.5
        elif tok in QUARTER_MORE:
            mod = 0.25
        elif tok in QUARTER_LESS:
            mod = -0.25
        elif tok in HUNDRED:
            current = (current or 1) * 100
            seen_any = True
        elif tok in THOUSAND:
            total += (current or 1) * 1000
            current = 0.0
            seen_any = True
    if not seen_any:
        return None
    return int(round(total + current))


def find_numbers(tokens: list[str], skip: set[int] = frozenset()):
    """Return [(value, start, end)] for each spoken or written number in tokens."""
    out, i = [], 0
    while i < len(tokens):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        if i not in skip and _is_num_token(tokens[i], nxt):
            j = i
            run = []
            while j < len(tokens) and j not in skip:
                n2 = tokens[j + 1] if j + 1 < len(tokens) else None
                if not _is_num_token(tokens[j], n2):
                    break
                # two plain digit groups in a row are two numbers, not one
                if run and re.fullmatch(r"\d+", tokens[j]) and re.fullmatch(r"\d+", run[-1]):
                    break
                run.append(tokens[j])
                j += 1
            v = _value(run)
            if v is not None:
                out.append((v, i, j))
            i = max(j, i + 1)
        else:
            i += 1
    return out

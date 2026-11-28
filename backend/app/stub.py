"""Stub dialog for task A0. Canned replies so lane B can build the screen.

It does not parse text or save anything. Real logic replaces this in A1-A4.
"""
from .models import Draft, Summary, TurnRequest, TurnResponse

# Per-device memory: last reply (for "repeat") and failures in a row.
_last: dict[str, TurnResponse] = {}
_fails: dict[str, int] = {}


def _canned_draft(today: str) -> Draft:
    return Draft(kind="work", date=today, contractor="Raju", site="Sector 14",
                 shift="full", rate=800, advance=200)


def handle(req: TurnRequest) -> TurnResponse:
    dev = req.device_id
    if req.action == "repeat" and dev in _last:
        return _last[dev]

    if req.action == "fail" or (req.action is None and not req.text.strip()):
        _fails[dev] = _fails.get(dev, 0) + 1
        resp = TurnResponse(
            state="error",
            say="साफ़ सुनाई नहीं दिया। दोबारा बोलिए।",
            show="Saaf sunai nahi diya. Dobara boliye.",
            show_form=_fails[dev] >= 2,
        )
        _last[dev] = resp
        return resp

    _fails[dev] = 0
    if req.action == "confirm":
        resp = TurnResponse(
            state="saved",
            say="सेव हो गया। राजू का कुल बाकी 600।",
            show="Save ho gaya. Raju ka kul baaki 600. (stub)",
            summary=Summary(contractor="Raju", earned=800, advances=200, payments=0, balance=600),
        )
    elif req.action == "cancel":
        resp = TurnResponse(
            state="idle",
            say="ठीक है, रद्द कर दिया। कुछ सेव नहीं हुआ।",
            show="Theek hai, radd kar diya. Kuch save nahi hua.",
        )
    else:  # any text: pretend it was the log flow sentence
        resp = TurnResponse(
            state="confirm",
            say="राजू, सेक्टर 14, पूरा दिन, रेट 800। कमाए 800, खर्ची 200, इस एंट्री का बाकी 600। सही है?",
            show="Raju, Sector 14, poora din, rate 800. Kamaaye 800, kharchi 200, "
                 "is entry ka baaki 600. Sahi hai? (stub)",
            draft=_canned_draft(req.today),
            summary=Summary(contractor="Raju", earned=800, advances=200, payments=0, balance=600),
        )
    _last[dev] = resp
    return resp

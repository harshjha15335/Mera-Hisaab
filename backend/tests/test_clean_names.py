"""Fix (#24): HTML or symbols in speech or the tap form never reach a stored name."""
import datetime as dt

import pytest

from app.parser import parse
from app.text import clean_name

T = dt.date(2026, 11, 29)


@pytest.mark.parametrize("raw,clean", [("<b>Raju</b>", "Raju"), ("<script>x</script>Raju", "x Raju"),
                                       ("राजू", "राजू"), ("Sector 14", "Sector 14"), ("R&a;j=u", "R a j u"),
                                       ("<img src=x onerror=alert(1)>", ""), (None, "")])
def test_clean_name(raw, clean):
    assert clean_name(raw) == clean


def test_voice_tags_dropped():
    f = parse("Aaj <b>Raju</b> ke saath poora din kaam kiya, aath sau dihadi", T)["fields"]
    assert (f["contractor"], f["contractor_key"], f["rate"]) == ("Raju", "raju", 800)


def test_tap_form_tags_dropped(api):
    r = api("t1", source="tap", fields={"kind": "work", "contractor": "<b>Raju</b>", "site": "<i>Sector 9</i>",
                                        "shift": "full", "rate": "900"})
    assert r["state"] == "confirm" and r["draft"]["contractor"] == "Raju" and r["draft"]["site"] == "Sector 9"


def test_tap_form_only_tags_asks_contractor(api):
    r = api("t2", source="tap", fields={"kind": "work", "contractor": "<img src=x>", "shift": "full",
                                        "rate": "900"})
    assert r["state"] == "need_field" and r["missing"] == "contractor"

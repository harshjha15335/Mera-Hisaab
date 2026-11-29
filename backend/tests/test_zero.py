"""Fix: "kharchi zero" (and other ways of saying no advance) at confirmation."""
import datetime as dt

import pytest

from app.parser import parse
from app.text import find_numbers, tokenize

LOG = "Aaj Raju ke saath poora din kaam kiya, aath sau dihadi, do sau kharchi"


@pytest.mark.parametrize("text", ["zero", "shunya", "शून्य", "0", "sifar"])
def test_zero_is_a_number(text):
    _, toks = tokenize(text)
    assert find_numbers(toks)[0][0] == 0


@pytest.mark.parametrize("text", ["kharchi zero", "kharchi zero thi", "nahi, kharchi zero thi",
                                  "खर्ची शून्य", "kharchi 0", "kharchi nahi mili", "kharchi kuch nahi",
                                  "koi kharchi nahi thi", "खर्ची नहीं मिली"])
def test_parse_zero_advance(text):
    assert parse(text, dt.date(2026, 11, 29))["fields"].get("advance") == 0


@pytest.mark.parametrize("text", ["kharchi zero", "nahi, kharchi zero thi", "kharchi nahi mili",
                                  "खर्ची शून्य"])
def test_zero_advance_at_confirm(api, text):
    r = api("z", LOG)
    assert r["state"] == "confirm" and r["summary"]["balance"] == 600
    r = api("z", text)
    assert r["state"] == "confirm"
    assert r["draft"]["advance"] == 0 and r["summary"]["balance"] == 800
    assert api("z", "sahi hai")["summary"]["balance"] == 800


def test_plain_nahi_still_asks_what_to_change(api):
    api("z2", LOG)
    r = api("z2", "nahi")
    assert r["state"] == "need_field" and "Kya badalna hai" in r["show"]

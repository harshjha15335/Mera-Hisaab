"""Fix (#31 item 3): Hindi number words 11-99, in Devanagari and Roman."""
import datetime as dt

import pytest

from app.parser import parse
from app.text import find_numbers, tokenize

T = dt.date(2026, 11, 29)


@pytest.mark.parametrize("text,value", [
    ("चौदह", 14), ("पच्चीस", 25), ("पैंतालीस", 45), ("निन्यानवे", 99), ("अड़तीस", 38), ("इक्यावन", 51),
    ("chaudah", 14), ("pachchis", 25), ("unnis", 19), ("bayalis", 42), ("ninyanve", 99),
    ("पच्चीस सौ", 2500), ("साढ़े बारह सौ", 1250), ("बारह सौ पचास", 1250), ("ek hazaar pachchis", 1025),
    ("saath sau", 700),
])
def test_number_words(text, value):
    _, toks = tokenize(text)
    assert find_numbers(toks)[0][0] == value


def test_saath_is_still_with():
    f = parse("Aaj Raju ke saath poora din kaam kiya aath sau", T)["fields"]
    assert f["contractor"] == "Raju" and f["rate"] == 800


@pytest.mark.parametrize("text", ["सेक्टर चौदह में राजू के साथ पूरा दिन काम किया आठ सौ",
                                  "Sector chaudah mein Raju ke saath poora din kaam kiya aath sau",
                                  "सेक्टर 14 में राजू के साथ पूरा दिन काम किया आठ सौ"])
def test_sector_number_word(text):
    f = parse(text, T)["fields"]
    assert (f["site"], f["contractor"], f["rate"]) == ("Sector 14", "Raju", 800)


def test_rate_in_words_above_ninety_nine(api):
    r = api("n1", "राजू के साथ पूरा दिन काम किया, साढ़े बारह सौ दिहाड़ी, पच्चीस खर्ची")
    assert r["state"] == "confirm" and r["draft"]["rate"] == 1250 and r["draft"]["advance"] == 25

"""Fix (#31 items 1 and 5): परसों is the day before yesterday; "1 poora din" is singular."""
import datetime as dt

import pytest

from app.parser import parse

T = dt.date(2026, 11, 29)


@pytest.mark.parametrize("text", ["परसों राजू के साथ पूरा दिन काम किया था आठ सौ",
                                  "parson Raju ke saath poora din kaam kiya tha aath sau"])
def test_parson_is_two_days_ago(text):
    p = parse(text, T)
    assert p["intent"] == "work" and p["fields"]["date"] == "2026-11-27"


def test_parson_entry_does_not_clash_with_today(api):
    api("p1", "आज राजू के साथ पूरा दिन काम किया आठ सौ")
    api("p1", "सही है")
    r = api("p1", "परसों राजू के साथ पूरा दिन काम किया था आठ सौ")
    assert r["state"] == "confirm" and r["draft"]["date"] == "2026-11-27" and r["draft"]["added_later"]


def test_day_count_singular_and_plural(api):
    api("p2", "आज राजू के साथ पूरा दिन काम किया आठ सौ")
    api("p2", "सही है")
    r = api("p2", "kitne din kaam kiya")
    assert "1 poora din aur 0 aadhe din" in r["show"] and "1 पूरा दिन" in r["say"]
    api("p2", "kal bhi Raju ke yahan aadha din kaam kiya tha")
    api("p2", "sahi hai")
    assert "1 poora din aur 1 aadha din" in api("p2", "kitne din kaam kiya")["show"]

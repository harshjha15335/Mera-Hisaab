"""Fix (#31 item 2): "एडवांस" is an advance; it must never become the rate."""
import datetime as dt

import pytest

from app.parser import parse

T = dt.date(2026, 11, 29)


@pytest.mark.parametrize("text", ["आठ सौ दिहाड़ी, दो सौ एडवांस", "aath sau dihadi, do sau advance",
                                  "aath sau dihadi do sau advans mila"])
def test_advance_word_tags_advance(text):
    f = parse(text, T)["fields"]
    assert (f.get("rate"), f.get("advance")) == (800, 200)


def test_advance_while_rate_is_asked_is_kharchi_not_rate(api):
    assert api("v1", "राजू के साथ पूरा दिन काम किया")["missing"] == "rate"
    r = api("v1", "राजू ने पाँच सौ एडवांस दिया")
    assert r["state"] == "need_field" and r["missing"] == "rate"
    assert r["draft"]["advance"] == 500 and r["draft"]["rate"] is None
    r = api("v1", "आठ सौ")
    assert r["state"] == "confirm" and r["summary"]["balance"] == 300


def test_advance_at_work_confirm_updates_kharchi(api):
    api("v2", "राजू के साथ पूरा दिन काम किया आठ सौ")
    r = api("v2", "राजू ने पाँच सौ एडवांस दिया")
    assert r["state"] == "confirm" and r["draft"]["kind"] == "work"
    assert r["draft"]["advance"] == 500 and r["summary"]["balance"] == 300


def test_advance_with_no_open_entry_is_a_payment(api):
    api("v3", "राजू के साथ पूरा दिन काम किया आठ सौ")
    api("v3", "सही है")
    r = api("v3", "राजू ने पाँच सौ एडवांस दिया")
    assert r["draft"]["kind"] == "payment" and r["draft"]["amount"] == 500
    assert api("v3", "सही है")["summary"]["balance"] == 300


def test_plain_payment_at_work_confirm_still_starts_payment(api):
    api("v4", "Raju ke saath poora din kaam kiya aath sau")
    api("v4", "sahi hai")
    assert api("v4", "Raju ne hazaar rupaye diye")["draft"]["kind"] == "payment"

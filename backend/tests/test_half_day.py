"""Fix: a half day at an odd rate asks for the half-day amount instead of rounding down."""
ENTRIES = lambda api, dev: api.client.get("/api/entries", params={"device_id": dev}).json()["entries"]
ODD = "Aaj Raju ke saath aadha din kaam kiya, 801 dihadi"


def test_odd_half_day_asks_amount(api):
    r = api("h1", ODD)
    assert r["state"] == "need_field" and r["missing"] == "amount"
    assert [c["value"] for c in r["choices"]] == ["400", "401"]


def test_answer_by_voice_is_saved_and_counted(api):
    api("h2", ODD)
    r = api("h2", "चार सौ एक")
    assert r["state"] == "confirm" and r["summary"]["earned"] == 401
    r = api("h2", "sahi hai")
    assert r["summary"]["earned"] == 401 and r["summary"]["payments"] == 0 and r["summary"]["balance"] == 401
    e = ENTRIES(api, "h2")[0]
    assert e["kind"] == "work" and e["earned"] == 401


def test_amount_said_with_mile_is_accepted(api):
    api("h3", ODD)
    assert api("h3", "chaar sau mile")["summary"]["earned"] == 400


def test_amount_above_rate_is_asked_again(api):
    api("h4", ODD)
    r = api("h4", "nau sau")
    assert r["state"] == "need_field" and r["missing"] == "amount"


def test_even_half_day_does_not_ask(api):
    r = api("h5", "Aaj Raju ke saath aadha din kaam kiya, saade saat sau dihadi")
    assert r["state"] == "confirm" and r["summary"]["earned"] == 375


def test_switching_to_full_day_drops_half_amount(api):
    api("h6", ODD)
    api("h6", "400")
    r = api("h6", "nahi, poora din tha")
    assert r["state"] == "confirm" and r["summary"]["earned"] == 801 and r["draft"]["amount"] is None


def test_tap_form_odd_half_day(api):
    r = api("h7", source="tap", fields={"kind": "work", "contractor": "Raju", "shift": "half", "rate": "701"})
    assert r["missing"] == "amount"
    assert api("h7", "350", source="tap")["summary"]["earned"] == 350

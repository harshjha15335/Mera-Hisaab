import datetime as dt
import uuid

import pytest
from fastapi.testclient import TestClient

from app import dialog, ledger
from app.main import app
from app.parser import parse
from app.text import find_numbers, name_key, tokenize

TODAY = "2026-11-29"
T = dt.date(2026, 11, 29)


@pytest.fixture()
def client():
    ledger.connect(":memory:")
    dialog.reset()
    with TestClient(app) as c:
        ledger.connect(":memory:")
        yield c


def say(c, dev, text, **kw):
    r = c.post("/api/turn", json={"device_id": dev, "today": TODAY, "text": text, **kw})
    assert r.status_code == 200
    return r.json()


# ---------- numbers and names ----------
@pytest.mark.parametrize("text,value", [
    ("aath sau", 800), ("आठ सौ", 800), ("800", 800), ("८००", 800), ("₹1,000", 1000),
    ("ek hazaar do sau", 1200), ("hazaar", 1000), ("साढ़े सात सौ", 750), ("dedh hazaar", 1500),
    ("ढाई सौ", 250), ("saath sau", 700), ("teen sau", 300), ("eight hundred", 800),
])
def test_numbers(text, value):
    _, toks = tokenize(text)
    assert find_numbers(toks)[0][0] == value


def test_name_keys_match_across_scripts():
    assert name_key("राजू") == name_key("Raju") == name_key("Raaju") == "raju"


# ---------- parser ----------
@pytest.mark.parametrize("text", [
    "Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, aath sau dihadi, do sau kharchi mila",
    "आज राजू ठेकेदार के साथ सेक्टर 14 में पूरा दिन काम किया, आठ सौ दिहाड़ी, दो सौ खर्ची मिला",
    "Today I worked full day with Raju at Sector 14, rate 800, advance 200",
])
def test_parse_work_sentence(text):
    p = parse(text, T)
    assert p["intent"] == "work"
    f = p["fields"]
    assert (f["contractor_key"], f["site"], f["shift"], f["rate"], f["advance"]) == \
        ("raju", "Sector 14", "full", 800, 200)


def test_parse_other_intents():
    assert parse("Raju ne hazaar rupaye diye", T)["fields"]["amount"] == 1000
    assert parse("राजू ने हज़ार रुपये दिए", T)["intent"] == "payment"
    assert parse("Raju se kitna baaki hai?", T)["intent"] == "balance"
    assert parse("Kitna baaki hai", T)["intent"] == "balance"
    assert parse("Raju ka poora hisaab sunao", T)["intent"] == "statement"
    assert parse("sahi hai", T)["intent"] == "confirm"
    assert parse("सही है", T)["intent"] == "confirm"
    assert parse("cancel", T)["intent"] == "cancel"
    assert parse("Nahi, kharchi teen sau tha", T)["fields"] == {"advance": 300}
    p = parse("Kal bhi Raju ke yahan kaam kiya tha", T)
    assert p["backfill"] and p["fields"]["date"] == "2026-11-28"


# ---------- acceptance test from docs/CONTRACT.md ----------
def test_acceptance(client):
    dev = str(uuid.uuid4())
    r = say(client, dev, "Aaj Raju thekedar ke saath Sector 14 mein poora din kaam kiya, "
                         "aath sau dihadi, do sau kharchi mila")
    assert r["state"] == "confirm" and r["summary"]["balance"] == 600
    assert "Kamaaye 800, kharchi 200" in r["show"]

    r = say(client, dev, "Nahi, kharchi teen sau tha")
    assert r["state"] == "confirm" and r["summary"]["balance"] == 500
    r = say(client, dev, "Sahi hai")
    assert r["state"] == "saved" and r["summary"]["balance"] == 500

    r = say(client, dev, "Kal bhi Raju ke yahan kaam kiya tha")
    assert r["state"] == "confirm"
    assert r["draft"]["date"] == "2026-11-28" and r["draft"]["added_later"] is True
    assert r["draft"]["rate"] == 800 and r["draft"]["site"] == "Sector 14"
    assert r["draft"]["advance"] == 0
    r = say(client, dev, "sahi hai")
    assert r["summary"]["balance"] == 1300

    r = say(client, dev, "Raju ne hazaar rupaye diye")
    assert r["state"] == "confirm"
    r = say(client, dev, "haan sahi hai")
    assert r["state"] == "saved" and r["summary"]["balance"] == 300

    r = say(client, dev, "Kitne din kaam kiya?")
    assert "2 poore din" in r["show"]

    say(client, dev, "Aaj Raju ke saath aadha din kaam kiya, aath sau dihadi")
    r = say(client, dev, "cancel")
    assert r["state"] == "idle"
    r = say(client, dev, "Raju se kitna baaki hai?")
    assert r["summary"]["balance"] == 300
    assert "confirm nahi kiya" in r["show"]

    entries = client.get("/api/entries", params={"device_id": dev}).json()["entries"]
    assert len(entries) == 3
    assert all(e["confirmed_by_contractor"] is False for e in entries)


def test_missing_rate_is_asked(client):
    dev = "d-missing"
    r = say(client, dev, "Aaj Shyam ke saath poora din kaam kiya")
    assert r["state"] == "need_field" and r["missing"] == "rate"
    r = say(client, dev, "saat sau")
    assert r["state"] == "confirm" and r["draft"]["rate"] == 700


def test_missing_contractor_and_shift(client):
    dev = "d-missing2"
    r = say(client, dev, "aaj kaam kiya aath sau dihadi")
    assert r["missing"] == "contractor"
    r = say(client, dev, "Mohan")
    assert r["missing"] == "shift"
    r = say(client, dev, "aadha din")
    assert r["state"] == "confirm" and r["summary"]["earned"] == 400


def test_two_failures_open_form(client):
    dev = "d-fail"
    r = client.post("/api/turn", json={"device_id": dev, "today": TODAY, "action": "fail"}).json()
    assert not r["show_form"]
    r = say(client, dev, "hmm")
    assert r["state"] == "error" and r["show_form"]


def test_tap_form(client):
    dev = "d-tap"
    r = client.post("/api/turn", json={"device_id": dev, "today": TODAY, "source": "tap", "fields": {
        "kind": "work", "date": "2026-11-27", "contractor": "Raju", "site": "Sector 9", "shift": "full",
        "rate": "900", "advance": "100"}}).json()
    assert r["state"] == "confirm" and r["draft"]["added_later"] is True
    r = client.post("/api/turn", json={"device_id": dev, "today": TODAY, "action": "confirm"}).json()
    assert r["state"] == "saved" and r["summary"]["balance"] == 800


def test_overpayment_warns(client):
    dev = "d-over"
    say(client, dev, "Aaj Raju ke saath poora din kaam kiya aath sau dihadi")
    say(client, dev, "sahi hai")
    r = say(client, dev, "Raju ne hazaar rupaye diye")
    assert "zyada" in r["show"]


def test_nothing_saved_without_confirm(client):
    dev = "d-noconfirm"
    say(client, dev, "Aaj Raju ke saath poora din kaam kiya aath sau dihadi")
    assert client.get("/api/entries", params={"device_id": dev}).json()["entries"] == []


def test_demo_seed_and_clear(client):
    dev = "d-demo"
    client.post("/api/demo/seed", json={"device_id": dev, "today": TODAY})
    es = client.get("/api/entries", params={"device_id": dev}).json()["entries"]
    assert es and all(e["demo"] for e in es)
    client.post("/api/demo/clear", json={"device_id": dev})
    assert client.get("/api/entries", params={"device_id": dev}).json()["entries"] == []


def test_delete_entry(client):
    dev = "d-del"
    say(client, dev, "Aaj Raju ke saath poora din kaam kiya aath sau dihadi")
    say(client, dev, "sahi hai")
    e = client.get("/api/entries", params={"device_id": dev}).json()["entries"][0]
    assert client.delete(f"/api/entries/{e['id']}", params={"device_id": "other"}).status_code == 404
    assert client.delete(f"/api/entries/{e['id']}", params={"device_id": dev}).json()["ok"]

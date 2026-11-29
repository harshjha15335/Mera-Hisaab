"""Fix: a second work entry for the same contractor on one date asks edit or add."""
LOG = "Aaj Raju ke saath poora din kaam kiya, aath sau dihadi"
ENTRIES = lambda api, dev: api.client.get("/api/entries", params={"device_id": dev}).json()["entries"]


def _saved_first(api, dev):
    api(dev, LOG)
    assert api(dev, "sahi hai")["state"] == "saved"


def test_second_entry_asks_edit_or_add(api):
    _saved_first(api, "s1")
    r = api("s1", "Aaj Raju ke saath aadha din kaam kiya, aath sau dihadi")
    assert r["state"] == "choose"
    assert [c["label"] for c in r["choices"]] == ["Purani badlo", "Nayi jodo"]
    assert "pehle se" in r["show"]


def test_edit_replaces_old_entry(api):
    _saved_first(api, "s2")
    api("s2", "Aaj Raju ke saath aadha din kaam kiya, aath sau dihadi")
    r = api("s2", "purani badlo")
    assert r["state"] == "confirm" and "Purani entry badal jayegi" in r["show"]
    r = api("s2", "sahi hai")
    assert r["summary"]["balance"] == 400
    es = ENTRIES(api, "s2")
    assert len(es) == 1 and es[0]["shift"] == "half"


def test_add_keeps_both_and_counts_date_once(api):
    _saved_first(api, "s3")
    api("s3", "Aaj Raju ke saath aadha din kaam kiya, aath sau dihadi")
    r = api("s3", "नई जोड़ो")
    assert r["state"] == "confirm" and "alag entry" in r["show"]
    assert api("s3", "sahi hai")["summary"]["balance"] == 1200
    assert len(ENTRIES(api, "s3")) == 2
    assert "1 poora din" in api("s3", "kitne din kaam kiya")["show"]


def test_other_contractor_same_date_does_not_ask(api):
    _saved_first(api, "s4")
    r = api("s4", "Aaj Mohan ke saath aadha din kaam kiya, saat sau dihadi")
    assert r["state"] == "confirm"


def test_other_date_does_not_ask_and_cancel_saves_nothing(api):
    _saved_first(api, "s5")
    assert api("s5", "Kal bhi Raju ke yahan kaam kiya tha")["state"] == "confirm"
    api("s5", "cancel")
    api("s5", "Aaj Raju ke saath aadha din kaam kiya, aath sau dihadi")
    assert api("s5", "cancel")["state"] == "idle"
    assert len(ENTRIES(api, "s5")) == 1


def test_tap_form_also_asks(api):
    _saved_first(api, "s6")
    r = api("s6", source="tap", fields={"kind": "work", "contractor": "Raju", "shift": "full", "rate": "900"})
    assert r["state"] == "choose"


def test_edit_in_devanagari(api):
    _saved_first(api, "s7")
    api("s7", "आज राजू के साथ आधा दिन काम किया, आठ सौ दिहाड़ी")
    assert "Purani entry" in api("s7", "पुरानी बदलो")["show"]

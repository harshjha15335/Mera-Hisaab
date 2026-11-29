"""Fix: a rate spoken while another field is being asked is kept, not dropped."""
import pytest


@pytest.mark.parametrize("answer", ["Raju, aath sau", "Raju aath sau", "राजू, आठ सौ", "Raju 800"])
def test_rate_with_contractor_answer(api, answer):
    r = api("k1", "aaj poora din kaam kiya")
    assert r["missing"] == "contractor"
    r = api("k1", answer)
    assert r["state"] == "confirm" and r["draft"]["contractor"] == "Raju" and r["draft"]["rate"] == 800


@pytest.mark.parametrize("answer,has_shift", [("aath sau", False), ("poora din, aath sau", True),
                                              ("पूरा दिन आठ सौ", True), ("800", False)])
def test_rate_with_shift_answer(api, answer, has_shift):
    r = api("k2", "aaj Raju ke saath kaam kiya")
    assert r["missing"] == "shift"
    r = api("k2", answer)
    assert r["draft"]["rate"] == 800
    if has_shift:
        assert r["state"] == "confirm" and r["summary"]["earned"] == 800
    else:
        assert r["state"] == "need_field" and r["missing"] == "shift"


def test_number_when_rate_known_asks_rate_or_advance_and_keeps_answer(api):
    r = api("k3", "aaj aath sau dihadi poora din kaam kiya")
    assert r["missing"] == "contractor"
    r = api("k3", "Raju, do sau")
    assert r["state"] == "choose" and r["draft"]["contractor"] == "Raju"
    r = api("k3", "kharchi do sau")
    assert r["state"] == "confirm" and r["summary"]["balance"] == 600


def test_rate_out_of_range_still_rejected(api):
    api("k4", "aaj poora din kaam kiya")
    r = api("k4", "Raju, das hazaar")
    assert r["state"] == "need_field" and r["missing"] == "rate"

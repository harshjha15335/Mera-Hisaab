"""Fix (#48): only a clear yes saves. Noise that merely contains "haan"/"theek"/"yes" saves nothing."""
import datetime as dt

import pytest

from app.parser import parse

T = dt.date(2026, 11, 29)
LOG = "aaj Raju ke saath poora din kaam kiya 800 dihadi"
ENTRIES = lambda api, dev: api.client.get("/api/entries", params={"device_id": dev}).json()["entries"]


@pytest.mark.parametrize("noise", ["haan woh dekho gaadi aa rahi hai", "arre haan bhai chalo",
                                   "theek hai kal milte hain", "yes sir coming", "हाँ वो देखो गाड़ी आ रही है"])
def test_noise_at_readback_saves_nothing(api, noise):
    assert api("c1", LOG)["state"] == "confirm"
    r = api("c1", noise)
    assert r["state"] != "saved" and ENTRIES(api, "c1") == []
    r = api("c1", "sahi hai")                      # the real yes still works right after
    assert r["state"] == "saved" and len(ENTRIES(api, "c1")) == 1


@pytest.mark.parametrize("yes", ["haan", "sahi hai", "haan sahi hai", "theek hai", "haan ji", "ok",
                                 "bilkul sahi hai bhai", "haan save kar do", "सही है", "हाँ जी", "ठीक है",
                                 "yes", "Haan, sahi hai."])
def test_real_yes_saves(api, yes):
    api("c2", LOG)
    assert api("c2", yes)["state"] == "saved"


def test_yes_with_a_number_is_not_a_blind_confirm():
    assert parse("haan ji 900", T)["intent"] != "confirm"


def test_no_still_asks_what_to_change(api):
    api("c3", LOG)
    r = api("c3", "na na na")
    assert r["state"] == "need_field" and ENTRIES(api, "c3") == []


def test_confirm_button_still_works_after_noise(api):
    api("c4", LOG)
    api("c4", "arre haan bhai chalo")
    assert api("c4", action="confirm")["state"] == "saved"

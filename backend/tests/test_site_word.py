"""Fixes: #25 "Ramesh ke site pe" finds the contractor; #31 item 4 "साइड" is the word site, not a name."""
import datetime as dt

import pytest

from app.parser import parse

T = dt.date(2026, 11, 29)


@pytest.mark.parametrize("text", ["aaj Ramesh ke site pe poora din, dihadi ek hazaar",
                                  "आज रमेश के साइट पे पूरा दिन, दिहाड़ी एक हज़ार",
                                  "आज रमेश के साइड पर पूरा दिन, दिहाड़ी एक हज़ार"])
def test_contractor_before_ke_site(text):
    f = parse(text, T)["fields"]
    assert (f["contractor_key"], f["shift"], f["rate"]) == ("ramesh", "full", 1000)
    assert f.get("site") is None


def test_said_is_not_a_site_name():
    f = parse("राजू के साथ साइड पर पूरा दिन काम किया आठ सौ", T)["fields"]
    assert f["contractor"] == "Raju" and f.get("site") is None


@pytest.mark.parametrize("text,site", [("Rohini site pe Raju ke saath poora din aath sau", "Rohini Site"),
                                       ("Sector 14 mein Raju ke saath poora din aath sau", "Sector 14"),
                                       ("DLF phase 2 mein Raju ke saath poora din aath sau", "Phase 2")])
def test_named_sites_still_work(text, site):
    assert parse(text, T)["fields"]["site"] == site


def test_ramesh_flow_goes_straight_to_confirm(api):
    r = api("r1", "aaj Ramesh ke site pe poora din, dihadi ek hazaar")
    assert r["state"] == "confirm" and r["draft"]["contractor"] == "Ramesh" and r["draft"]["rate"] == 1000

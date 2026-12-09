import pytest

import naijastats as ns


def test_thirty_seven_units():
    df = ns.states()
    assert len(df) == 37
    assert df["state"].is_unique and df["iso_code"].is_unique
    assert df["iso_code"].str.match(r"^NG-[A-Z]{2}$").all()


def test_zone_counts():
    counts = dict(zip(ns.zones()["zone"], ns.zones()["n_states"]))
    assert counts == {
        "North Central": 7,
        "North East": 6,
        "North West": 7,
        "South East": 5,
        "South South": 6,
        "South West": 6,
    }


def test_zone_filter_and_error():
    assert set(ns.states(zone="South South")["state"]) >= {"Bayelsa", "Rivers"}
    with pytest.raises(ValueError):
        ns.states(zone="Middle Belt")

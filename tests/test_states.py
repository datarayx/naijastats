import pytest

import naijadata as nd


def test_thirty_seven_units():
    df = nd.states()
    assert len(df) == 37
    assert df["state"].is_unique and df["iso_code"].is_unique
    assert df["iso_code"].str.match(r"^NG-[A-Z]{2}$").all()


def test_zone_counts():
    counts = dict(zip(nd.zones()["zone"], nd.zones()["n_states"]))
    assert counts == {
        "North Central": 7, "North East": 6, "North West": 7,
        "South East": 5, "South South": 6, "South West": 6,
    }


def test_zone_filter_and_error():
    assert set(nd.states(zone="South South")["state"]) >= {"Bayelsa", "Rivers"}
    with pytest.raises(ValueError):
        nd.states(zone="Middle Belt")

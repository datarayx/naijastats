import pytest

import naijastats as ns

STATES = set(ns.states()["state"])


def test_population_adds_up_to_the_national_figure():
    df = ns.population(sex="all")
    assert len(df) == 111 and set(df["state"]) == STATES
    by = df.pivot(index="state", columns="sex", values="population")
    assert (by["male"] + by["female"] == by["total"]).all()
    assert by.sum().to_dict() == {"total": 221250127, "male": 112434239, "female": 108815888}


def test_poverty_adds_up_and_stays_inside_its_interval():
    df = ns.poverty()
    assert len(df) == 37 and set(df["state"]) == STATES
    assert df["headcount_pct"].between(df["headcount_low"], df["headcount_high"]).all()
    assert df["poor_millions"].sum() == pytest.approx(132.92)
    # the index is the share of poor people times how much they lack
    assert (df["headcount_pct"] * df["intensity_pct"] / 1e4 - df["mpi"]).abs().max() < 0.002


def test_state_jobs_agree_with_their_counts():
    df = ns.jobs("state", sex="all")
    assert len(df) == 111 and set(df["state"]) == STATES and df.notna().all().all()
    assert (df["employed"] + df["unemployed"] - df["labour_force"]).abs().max() <= 2
    rate = 100 * df["unemployed"] / df["labour_force"]
    assert (rate - df["unemployment_rate"]).abs().max() < 0.06
    t = df[df["sex"] == "total"]
    assert 100 * t["unemployed"].sum() / t["labour_force"].sum() == pytest.approx(5.4, abs=0.05)


def test_national_jobs():
    df = ns.jobs()
    assert len(df) == 6 and df["date"].is_monotonic_increasing
    assert df["unemployment_rate"].tolist() == [5.3, 4.1, 4.2, 5.0, 5.3, 4.3]
    assert df.attrs["publisher"].startswith("National Bureau")


def test_state_names_are_cleaned_and_checked():
    assert ns.population("FCT Abuja")["state"].tolist() == ["Federal Capital Territory"]
    assert len(ns.jobs(state=["Lagos", "Kano"])) == 2
    with pytest.raises(ValueError, match="Unknown state"):
        ns.poverty("Atlantis")
    with pytest.raises(ValueError, match="sex"):
        ns.population(sex="men")
    with pytest.raises(ValueError, match="level"):
        ns.jobs("zone")


def test_they_merge_with_other_state_tables():
    df = ns.population().merge(ns.poverty(), on="state").merge(ns.states(), on="state")
    assert len(df) == 37


def test_sources_listed():
    assert {"jobs", "poverty", "population"} <= set(ns.sources()["function"])

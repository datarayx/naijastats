"""The NBS backup: used only when NBS fails, filtered like the live data, always with a warning."""

import importlib
import json

import pandas as pd
import pytest

import naijastats as ns
from naijastats import _mirror
from naijastats._http import NaijaDataError, SourceUnreachableError

nbs = importlib.import_module("naijastats.nbs")
food = importlib.import_module("naijastats.food")
gdp_mod = importlib.import_module("naijastats.gdp")
faac_mod = importlib.import_module("naijastats.faac")

MANIFEST = {
    "inflation": {"built": "2026-12-20", "rows": 6, "latest": "2026-11"},
    "state_inflation": {"built": "2026-12-20", "rows": 4, "latest": "2026-11"},
    "food_national": {"built": "2026-12-20", "rows": 3, "latest": "2026-11"},
    "food_zone": {"built": "2026-12-20", "rows": 2, "latest": "2026-11"},
    "gdp_2019": {"built": "2026-12-20", "rows": 2, "latest": "2026-07"},
    "faac_state": {"built": "2026-12-20", "rows": 4, "latest": "2026-06"},
}

TABLES = {
    "inflation": pd.DataFrame(
        {
            "date": ["2026-10-01", "2026-11-01"] * 3,
            "measure": ["headline"] * 2 + ["food"] * 2 + ["core"] * 2,
            "index": [130.0, 131.0, 140.0, 141.0, 120.0, 121.0],
            "index_12m_avg": [125.0] * 6,
            "mom_pct": [1.0] * 6,
            "yoy_pct": [16.0, 15.5, 14.0, 13.5, 18.0, 17.0],
            "avg12m_pct": [20.0] * 6,
        }
    ),
    "state_inflation": pd.DataFrame(
        {
            "date": ["2026-10-01", "2026-10-01", "2026-11-01", "2026-11-01"],
            "state": ["Lagos", "Kano", "Lagos", "Kano"],
            "measure": ["headline"] * 4,
            "index": [130.0, 128.0, 131.0, 129.0],
            "yoy_pct": [17.0, 14.0, 16.0, 13.0],
            "mom_pct": [1.0, 1.1, 0.9, 0.8],
        }
    ),
    "food_national": pd.DataFrame(
        {
            "date": ["2026-10-01", "2026-11-01", "2026-11-01"],
            "item": ["Beans Brown", "Beans Brown", "Garri white"],
            "price": [2000.0, 2100.0, 1500.0],
        }
    ),
    "gdp_2019": pd.DataFrame(
        {
            "date": ["2026-04-01", "2026-04-01", "2026-04-01"],
            "frequency": ["quarterly"] * 3,
            "prices": ["real", "real", "nominal"],
            "sector": ["gdp", "agriculture", "gdp"],
            "value": [100000.0, 25000.0, 150000.0],
        }
    ),
    "food_zone": pd.DataFrame(
        {
            "date": ["2026-11-01"] * 2,
            "item": ["Beans Brown"] * 2,
            "zone": ["North West", "South West"],
            "price": [1900.0, 2300.0],
        }
    ),
}


FAAC_STATE = pd.DataFrame(
    {
        "date": ["2026-05-01", "2026-05-01", "2026-06-01", "2026-06-01"],
        "shared": ["2026-06-01", "2026-06-01", "2026-07-01", "2026-07-01"],
        "state": ["Kano", "Lagos", "Kano", "Lagos"],
        "item": ["total_net"] * 4,
        "label": ["Total Net Amount"] * 4,
        "value": [9.0e10, 1.1e11, 9.5e10, 1.2e11],
    }
)


@pytest.fixture
def nbs_down(monkeypatch):
    """NBS unreachable; the backup on GitHub serves the tables above."""
    monkeypatch.setenv("NAIJASTATS_MIRROR", "1")
    calls = []

    def mirror_get_text(url, timeout=30):
        calls.append(url)
        if url.endswith("manifest.json"):
            return json.dumps(MANIFEST)
        name = url.rsplit("/", 1)[1].removesuffix(".csv")
        return TABLES[name].to_csv(index=False)

    def down(*a, **k):
        raise NaijaDataError("Could not fetch https://microdata.nigerianstat.gov.ng: timed out")

    def mirror_get_bytes(url, timeout=120):
        calls.append(url)
        assert url.endswith("/nbs/faac_state.csv.gz")
        return _gz(FAAC_STATE)

    monkeypatch.setattr(_mirror, "get_text", mirror_get_text)
    monkeypatch.setattr(_mirror, "get_bytes", mirror_get_bytes)
    monkeypatch.setattr(faac_mod, "faac_releases", down)
    monkeypatch.setattr(nbs, "cpi_releases", down)
    monkeypatch.setattr(food, "food_releases", down)
    monkeypatch.setattr(gdp_mod, "_nbs_frame", down)
    return calls


def _gz(df: pd.DataFrame) -> bytes:
    import gzip

    return gzip.compress(df.to_csv(index=False).encode())


def test_faac_falls_back_with_warning(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning, match="2026-06"):
        latest = ns.faac()
    assert latest["date"].unique().tolist() == [pd.Timestamp("2026-06-01")]
    assert list(latest.columns) == ["date", "shared", "state", "item", "label", "value"]
    with pytest.warns(_mirror.MirrorDataWarning):
        kano = ns.faac("kano", start="2026-05", item="total_net")
    assert kano["value"].tolist() == [9.0e10, 9.5e10]
    assert pd.api.types.is_datetime64_any_dtype(kano["shared"])


def test_inflation_falls_back_with_warning(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning, match=r"backup.*2026-12-20.*2026-11"):
        df = ns.inflation(measure="headline", start="2026-11")
    assert df["yoy_pct"].tolist() == [15.5]
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert any(u.endswith("/nbs/inflation.csv") for u in nbs_down)
    # the backup keeps its old column names; users get the new ones
    assert df["cpi"].tolist() == [131.0] and "index" not in df and "cpi_12m_avg" in df
    assert issubclass(_mirror.MirrorDataWarning, ns.StaleCacheWarning)


def test_state_inflation_latest_month_and_ranges(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning):
        latest = ns.state_inflation()
    assert set(latest["date"]) == {pd.Timestamp("2026-11-01")} and len(latest) == 2
    with pytest.warns(_mirror.MirrorDataWarning):
        oct_ = ns.state_inflation(month="2026-10")
    assert oct_.set_index("state").loc["Kano", "yoy_pct"] == 14.0
    with pytest.warns(_mirror.MirrorDataWarning):
        both = ns.state_inflation(start="2026-10", end="2026-11")
    assert len(both) == 4


def test_state_inflation_month_missing_from_backup_raises_original(nbs_down):
    with (
        pytest.raises(NaijaDataError, match="nigerianstat"),
        pytest.warns(_mirror.MirrorDataWarning),
    ):
        ns.state_inflation(month="2025-01")


def test_food_prices_fall_back_and_filter(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning):
        latest = ns.food_prices()
    assert set(latest["item"]) == {"Beans Brown", "Garri white"}
    assert set(latest["date"]) == {pd.Timestamp("2026-11-01")}
    with pytest.warns(_mirror.MirrorDataWarning):
        beans = ns.food_prices("beans", start="2026-10")
    assert beans["price"].tolist() == [2000.0, 2100.0]
    with pytest.warns(_mirror.MirrorDataWarning):
        zones = ns.food_prices(level="zone")
    assert set(zones["zone"]) == {"North West", "South West"}


def test_switched_off_raises_the_nbs_error(nbs_down, monkeypatch):
    monkeypatch.setenv("NAIJASTATS_MIRROR", "0")
    with pytest.raises(NaijaDataError, match="nigerianstat"):
        ns.inflation()
    assert nbs_down == []  # the backup was not even contacted


def test_backup_unreachable_reports_both(nbs_down, monkeypatch):
    def also_down(url, timeout=30):
        raise NaijaDataError("Could not fetch raw.githubusercontent.com")

    monkeypatch.setattr(_mirror, "get_text", also_down)
    with pytest.raises(NaijaDataError, match=r"nigerianstat(.|\n)*backup(.|\n)*could not be used"):
        ns.inflation()


def test_live_nbs_never_touches_backup(monkeypatch):
    monkeypatch.setenv("NAIJASTATS_MIRROR", "1")
    monkeypatch.setattr(_mirror, "get_text", lambda *a, **k: pytest.fail("backup used"))
    live = TABLES["inflation"].assign(date=lambda d: pd.to_datetime(d["date"]))
    monkeypatch.setattr(nbs, "cpi_releases", lambda: "releases")
    monkeypatch.setattr(nbs, "_release_for", lambda m, r: "release")
    monkeypatch.setattr(nbs, "_load", lambda r, p: "raw")
    monkeypatch.setattr(nbs, "_parse_table1", lambda raw: live)
    assert len(ns.inflation()) == 6


def test_gdp_2019_falls_back(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning):
        df = ns.gdp(["gdp", "agriculture"], prices="real", frequency="quarterly")
    assert df.set_index("sector")["value"].to_dict() == {"gdp": 100000.0, "agriculture": 25000.0}


def test_warning_says_whether_nbs_was_down_or_changed(nbs_down, monkeypatch):
    def fail(error):
        def cpi_releases():
            raise error

        monkeypatch.setattr(nbs, "cpi_releases", cpi_releases)

    fail(SourceUnreachableError("timed out"))
    with pytest.warns(_mirror.MirrorDataWarning, match="could not be reached") as seen:
        ns.inflation()
    assert "changed" not in str(seen[0].message)

    fail(NaijaDataError("Sheet 'Table 1' not found"))
    with pytest.warns(_mirror.MirrorDataWarning, match="Sheet 'Table 1' not found") as seen:
        ns.inflation()
    text = str(seen[0].message)
    assert "could not be reached" not in text and "NBS may have changed" in text


def test_end_year_covers_the_backup_too(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning):
        assert len(ns.inflation("headline", start=2026, end=2026)) == 2


def test_faac_unknown_names_raise(nbs_down):
    with pytest.warns(_mirror.MirrorDataWarning):
        assert ns.faac("FCT").empty  # a real state that this month's table leaves out
    for kwargs in ({"state": "Lagoss"}, {"item": "total_nett"}):
        with (
            pytest.warns(_mirror.MirrorDataWarning),
            pytest.raises(ValueError, match="Unknown"),
        ):
            ns.faac(**kwargs)

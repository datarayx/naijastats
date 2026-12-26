import pandas as pd
import pytest
from food_fixtures import BASE, RELEASES_HTML, make_food_xlsx, make_zip, release_files

import naijastats as ns
from naijastats import _mirror, food, nbs
from naijastats._http import NaijaDataError


@pytest.fixture
def offline(monkeypatch):
    files = release_files()
    calls = []
    monkeypatch.setattr(food, "get_text", lambda url, timeout=30: RELEASES_HTML)

    def fake_bytes(url, timeout=120):
        calls.append(url)
        return files[url]

    monkeypatch.setattr(nbs, "get_bytes", fake_bytes)
    nbs._download.cache_clear()
    yield calls
    nbs._download.cache_clear()


def test_releases_skip_pdf_only_and_read_months(offline):
    rel = ns.food_releases()
    assert 1228 not in rel["resource_id"].tolist()  # PDF only
    months = dict(zip(rel["resource_id"], rel["months"]))
    assert months[1427] == [pd.Timestamp("2026-05-01")]
    assert months[1310] == [pd.Timestamp("2025-08-01"), pd.Timestamp("2025-09-01")]
    assert months[1240] == [pd.Timestamp("2025-03-01")]  # "March Tables": year from file name
    assert months[1230] == [pd.Timestamp("2025-01-01")]


def test_latest_national(offline):
    df = ns.food_prices()
    assert offline == [BASE + "1427"]  # only the newest release is downloaded
    assert list(df.columns) == [
        "date",
        "item",
        "price",
        "mom_pct",
        "yoy_pct",
        "highest_state",
        "highest_price",
        "lowest_state",
        "lowest_price",
    ]
    assert df["date"].unique().tolist() == [pd.Timestamp("2026-05-01")]
    assert sorted(df["item"]) == ["Agric hen eggs", "Beans Brown", "Smoked fish (Mackerel)"]
    beans = df.set_index("item").loc["Beans Brown"]
    assert beans["price"] == pytest.approx(2458.53 * 1.02, abs=0.01)
    assert beans["highest_state"] == "Abia" and beans["highest_price"] == pytest.approx(3230.87)
    assert beans["lowest_state"] == "Federal Capital Territory"
    assert pd.isna(df.set_index("item").loc["Smoked fish (Mackerel)", "yoy_pct"])


def test_zone_level_and_item_alias(offline):
    df = ns.food_prices(level="zone")
    assert list(df.columns) == ["date", "item", "zone", "price"]
    assert set(df["zone"]) == {
        "North Central",
        "North East",
        "North West",
        "South East",
        "South South",
        "South West",
    }
    fish = df[df["item"] == "Smoked fish (Mackerel)"]
    assert len(fish) == 5  # North East blank in the source
    assert "Smoked fish" not in set(df["item"])


def test_range_includes_combined_release_and_yearless_title(offline):
    df = ns.food_prices(item="beans", start="2025-01", end="2025-12")
    assert df["date"].dt.strftime("%Y-%m").tolist() == [
        "2025-01",
        "2025-02",
        "2025-03",
        "2025-08",
        "2025-09",
    ]
    assert BASE + "1427" not in offline


def test_item_filter_list_and_case(offline):
    df = ns.food_prices(item=["EGGS", "fish"])
    assert sorted(df["item"]) == ["Agric hen eggs", "Smoked fish (Mackerel)"]


def test_header_variants_zone(offline):
    df = ns.food_prices(level="zone", start="2025-01", end="2025-02")
    assert set(df["date"].dt.strftime("%Y-%m")) == {"2025-01", "2025-02"}
    assert df["zone"].nunique() == 6


def test_food_items(offline):
    items = ns.food_items()
    assert list(items.columns) == ["item", "price", "date"]
    assert len(items) == 3


def test_bad_level_and_empty_range(offline):
    with pytest.raises(ValueError):
        ns.food_prices(level="state")
    with pytest.raises(NaijaDataError):
        ns.food_prices(start="2030-01")


def test_no_usable_current_prices_raise_data_error(offline, monkeypatch):
    workbook = make_food_xlsx("Mar-25", "Feb-25", "Mar-24", scale=float("nan"))
    monkeypatch.setattr(nbs, "get_bytes", lambda url, **kwargs: workbook)
    with pytest.raises(NaijaDataError):
        ns.food_prices(start="2025-03", end="2025-03")


def test_partial_prices_keep_valid_items():
    raw = pd.DataFrame([["Item Label", "Average of Mar-25"], ["Rice", "-"], ["Beans", 1200]])
    result = food._parse_national(raw)
    assert result["item"].tolist() == ["Beans"]
    assert result["price"].tolist() == [1200]


@pytest.fixture
def missing_march(offline, monkeypatch):
    files = release_files()
    files[BASE + "1240"] = make_food_xlsx("Mar-25", "Feb-25", "Mar-24", scale=float("nan"))
    monkeypatch.setattr(nbs, "get_bytes", lambda url, **kwargs: files[url])
    monkeypatch.setenv("NAIJASTATS_MIRROR", "1")
    monkeypatch.setattr(_mirror, "_manifest", dict)
    monkeypatch.setattr(_mirror, "get_text", lambda url: "date,item,price\n2025-02-01,Beans,10\n")


def test_stale_backup_raises_original_food_error(missing_march):
    with (
        pytest.warns(_mirror.MirrorDataWarning),
        pytest.raises(NaijaDataError, match="usable prices"),
    ):
        ns.food_prices(start="2025-03", end="2025-03")


def test_matching_backup_filters_by_item_and_month(missing_march, monkeypatch):
    csv = "date,item,price\n2025-02-01,Beans,10\n2025-03-01,Beans,20\n2025-03-01,Rice,30\n"
    monkeypatch.setattr(_mirror, "get_text", lambda url: csv)
    with pytest.warns(_mirror.MirrorDataWarning):
        result = ns.food_prices("beans", start="2025-03", end="2025-03")
    assert result["price"].tolist() == [20]


def test_missing_month_keeps_other_live_releases(missing_march):
    with pytest.warns(UserWarning, match="2025-03"):
        result = ns.food_prices("beans", start="2025-03", end="2025-09")
    assert result["date"].dt.strftime("%Y-%m").tolist() == ["2025-08", "2025-09"]


def test_blank_month_in_zip_does_not_hide_other_month(offline, monkeypatch):
    archive = make_zip(
        {
            "aug.xlsx": make_food_xlsx("Aug-25", "Jul-25", "Aug-24", scale=float("nan")),
            "sep.xlsx": make_food_xlsx("Sep-25", "Aug-25", "Sep-24"),
        }
    )
    monkeypatch.setattr(nbs, "get_bytes", lambda url, **kwargs: archive)
    with pytest.warns(UserWarning, match="2025-08"):
        result = ns.food_prices("beans", start="2025-08", end="2025-09")
    assert result["date"].tolist() == [pd.Timestamp("2025-09-01")]
    with pytest.raises(NaijaDataError):
        ns.food_prices(start="2025-08", end="2025-08")


def test_no_releases(monkeypatch):
    monkeypatch.setattr(food, "get_text", lambda url, timeout=30: "<html></html>")
    with pytest.raises(NaijaDataError, match="layout may have changed"):
        ns.food_releases()


def test_state_price_parsing():
    assert food._state_price("Enugu (7,405.85)") == ("Enugu", pytest.approx(7405.85))
    assert food._state_price("FCT (100)")[0] == "Federal Capital Territory"
    state, price = food._state_price("")
    assert state is None and pd.isna(price)

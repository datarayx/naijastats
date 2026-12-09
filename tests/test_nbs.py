import pandas as pd
import pytest
from nbs_fixtures import RELEASES_HTML, make_xls, make_xlsx, make_zip

import naijastats as ns
from naijastats import nbs
from naijastats._http import NaijaDataError

OCT = "https://microdata.nigerianstat.gov.ng/index.php/catalog/154/download/1441"
MAR = "https://microdata.nigerianstat.gov.ng/index.php/catalog/154/download/1394"
JAN = "https://microdata.nigerianstat.gov.ng/index.php/catalog/154/download/1353"
JUN_TABLES = "https://microdata.nigerianstat.gov.ng/index.php/catalog/154/download/1255"


@pytest.fixture
def offline(monkeypatch):
    """Serve the release page and release files from local fixtures."""
    files = {
        OCT: make_zip(make_xlsx(), "cpi_1New_October2026.xlsx"),
        MAR: make_zip(make_xls(), "cpi_1New_March2026.xls", folder="March_2026"),
        JAN: make_zip(
            make_xlsx(extra_top_row=True, dates_as_datetime=True), "cpi_January2026.xlsx"
        ),
        JUN_TABLES: make_xlsx(),
    }
    calls = []
    monkeypatch.setattr(nbs, "get_text", lambda url, timeout=30: RELEASES_HTML)

    def fake_bytes(url, timeout=120):
        calls.append(url)
        return files[url]

    monkeypatch.setattr(nbs, "get_bytes", fake_bytes)
    nbs._download.cache_clear()
    yield calls
    nbs._download.cache_clear()


# ----------------------------------------------------------------- releases


def test_releases_one_usable_file_per_month(offline):
    rel = ns.cpi_releases()
    assert rel["month"].dt.strftime("%Y-%m").tolist() == [
        "2026-10",
        "2026-03",
        "2026-01",
        "2025-06",
    ]
    # June 2025: the PDF report is skipped in favour of the Excel "Tables" file
    june = rel[rel["month"] == "2025-06-01"].iloc[0]
    assert june["extension"] == "xlsx" and june["kind"] == "tables"
    # Non-monthly documents (rebasing highlights) are ignored
    assert not rel["title"].str.contains("Highlights").any()


def test_releases_all_documents(offline):
    allrel = ns.cpi_releases(with_tables_only=False)
    assert len(allrel) == 6 and "pdf" in set(allrel["extension"])


def test_old_2009_base_releases_are_excluded(offline):
    # December 2024 tables use the old 2009 base and must never be mixed in
    assert pd.Timestamp("2024-12-01") not in set(ns.cpi_releases()["month"])
    df = ns.state_inflation(end="2026-01")  # open-ended range must not reach 2024
    assert df["date"].min() >= pd.Timestamp("2025-01-01")
    with pytest.raises(NaijaDataError, match="No NBS CPI release"):
        ns.state_inflation(month="2024-12")


def test_releases_layout_change_is_reported(monkeypatch):
    monkeypatch.setattr(nbs, "get_text", lambda url, timeout=30: "<html>new site</html>")
    with pytest.raises(NaijaDataError, match="layout may have changed"):
        ns.cpi_releases()


# ----------------------------------------------------------------- national (Table 1)


def test_inflation_matches_published_october_2026(offline):
    df = ns.inflation()
    oct26 = df[df["date"] == "2026-10-01"].set_index("measure")
    assert oct26.loc["headline", "yoy_pct"] == pytest.approx(14.06)
    assert oct26.loc["food", "yoy_pct"] == pytest.approx(19.13)
    assert oct26.loc["core", "yoy_pct"] == pytest.approx(10.78)
    assert oct26.loc["all_less_farm", "yoy_pct"] == pytest.approx(10.91)
    assert oct26.loc["headline", "index"] == pytest.approx(147.02)
    assert oct26.loc["headline", "mom_pct"] == pytest.approx(0.43)
    assert offline == [OCT]  # only the latest release is downloaded


def test_inflation_columns_years_and_filters(offline):
    df = ns.inflation(measure="headline", start="2026-01")
    assert list(df.columns) == [
        "date",
        "measure",
        "index",
        "index_12m_avg",
        "mom_pct",
        "yoy_pct",
        "avg12m_pct",
    ]
    assert set(df["measure"]) == {"headline"}
    assert df["date"].min() == pd.Timestamp("2026-09-01")
    full = ns.inflation(measure=["headline", "food"])
    # year carried forward: 'Feb' row has no year cell but belongs to 2023
    assert pd.Timestamp("2023-02-01") in set(full["date"])
    # first month has no change values yet -> NaN, not 0
    jan23 = full[(full["date"] == "2023-01-01") & (full["measure"] == "headline")].iloc[0]
    assert pd.isna(jan23["mom_pct"]) and jan23["index"] == pytest.approx(66.7716)


def test_inflation_header_one_row_lower(monkeypatch):
    import io

    raw = pd.read_excel(
        io.BytesIO(make_xlsx(extra_top_row=True)),
        sheet_name="Table1",
        header=None,
        dtype=object,
        engine="openpyxl",
    )
    df = nbs._parse_table1(raw)
    assert df[(df["date"] == "2026-10-01") & (df["measure"] == "headline")]["yoy_pct"].iloc[
        0
    ] == pytest.approx(14.06)


def test_inflation_tolerates_spacer_row():
    import io

    raw = pd.read_excel(
        io.BytesIO(make_xlsx()), sheet_name="Table1", header=None, dtype=object, engine="openpyxl"
    )
    sep = raw.index[raw.iloc[:, 1].astype(str).str.startswith("September")][0]
    spacer = pd.DataFrame([[None] * raw.shape[1]], columns=raw.columns)
    raw = pd.concat([raw.iloc[:sep], spacer, raw.iloc[sep:]], ignore_index=True)
    df = nbs._parse_table1(raw)
    assert pd.Timestamp("2026-10-01") in set(df["date"])


def test_bad_measure():
    with pytest.raises(ValueError, match="Unknown measure"):
        ns.inflation(measure="fuel")


# ----------------------------------------------------------------- states (Table 5)


def test_state_inflation_latest(offline):
    df = ns.state_inflation()
    assert list(df.columns) == ["date", "state", "measure", "index", "yoy_pct", "mom_pct"]
    assert set(df["date"]) == {pd.Timestamp("2026-10-01")}
    lagos = df[(df["state"] == "Lagos")].set_index("measure")
    assert lagos.loc["food", "yoy_pct"] == pytest.approx(31.4294)
    assert lagos.loc["headline", "index"] == pytest.approx(150.3979)
    assert lagos.loc["headline", "mom_pct"] == pytest.approx(-1.7518)


def test_state_names_join_with_states_table(offline):
    df = ns.state_inflation(measure="headline")
    assert "Federal Capital Territory" in set(df["state"]) and "Abuja" not in set(df["state"])
    merged = df.merge(ns.states(), on="state", how="left")
    assert merged["zone"].notna().all()


def test_state_inflation_xls_and_datetime_headers(offline):
    mar = ns.state_inflation(month="2026-03")  # legacy .xls inside a sub-folder
    jan = ns.state_inflation(month="2026-01")  # header dates stored as real dates
    for df in (mar, jan):
        assert len(df) == 6 and df["yoy_pct"].notna().all()


def test_state_inflation_standalone_xlsx_release(offline):
    # Feb-Jun 2025 releases are a bare .xlsx file, which is itself a ZIP container internally
    df = ns.state_inflation(month="2025-06")
    assert offline == [JUN_TABLES]
    assert len(df) == 6 and df["yoy_pct"].notna().all()


def test_state_inflation_range_downloads_each_month(offline):
    df = ns.state_inflation(start="2026-01", end="2026-10")
    assert offline == [JAN, MAR, OCT]  # oldest first, one file per month
    assert len(df) == 3 * 3 * 2


def test_state_inflation_missing_month(offline):
    with pytest.raises(NaijaDataError, match="No NBS CPI release"):
        ns.state_inflation(month="2024-05")


def test_state_inflation_month_and_range_conflict(offline):
    with pytest.raises(ValueError):
        ns.state_inflation(month="2026-10", start="2026-01")


def test_downloads_are_cached(offline):
    ns.inflation()
    ns.inflation(measure="food")
    ns.state_inflation()
    assert offline == [OCT]


def test_zip_without_excel_is_reported():
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("report.pdf", b"%PDF")
    with pytest.raises(NaijaDataError, match="No Excel tables"):
        nbs._excel_from_release(buf.getvalue(), "CPI.zip")

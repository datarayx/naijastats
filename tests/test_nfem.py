import pytest

import naijastats as ns
from naijastats import cbn
from naijastats._http import NaijaDataError


def _rec(i, date, w, h, lo, c, s, deals="0", ib_deals="", total="", ib=""):
    return {
        "id": i,
        "ratedate": date,
        "weightedAvgRate": w,
        "highestrate": h,
        "lowestrate": lo,
        "closingrate": c,
        "simpleAvgRate": s,
        "noOfDeals": deals,
        "noOfDeals_InterBank": ib_deals,
        "nfeM_Total_Turnover": total,
        "interBank_Total_Turnover": ib,
    }


NFEM = [
    _rec(
        2514,
        "December-09-2026",
        "1393.6736",
        "1399.0000",
        "1391.0000",
        "1393.0000",
        "1394.0159",
        "0",
        "99",
        "0.0000",
        "89279926.5000",
    ),
    _rec(
        2513,
        "December-08-2026",
        "1389.9583",
        "1392.5000",
        "1387.5000",
        "1390.0000",
        "1390.9592",
        "286",
        "99",
        "867851637.2300",
        "249026471.8700",
    ),
    _rec(43, "February-03-2025", "1488.9900", "1500", "1480", "1499.0000", "1490"),
    _rec(
        44, "February-03-2025", "1488.9900", "1500", "1480", "1499.0000", "1490"
    ),  # exact duplicate
    _rec(1, "December-02-2024", "1661.1225", "1678.0000", "1650.0000", "1660.0000", "1662.7719"),
]


@pytest.fixture
def feed(fake_get):
    return fake_get(cbn, NFEM)


def test_columns_types_order(feed):
    df = ns.nfem_rates()
    assert list(df.columns) == cbn.NFEM_COLUMNS
    assert df["date"].is_monotonic_increasing
    assert df["date"].dt.year.min() == 2024
    assert len(df) == 4  # duplicate removed
    assert feed[0][0] == cbn.CBN_NFEM_URL


def test_values(feed):
    df = ns.nfem_rates().set_index("date")
    day = df.loc["2026-12-08"]
    assert day["nfem_rate"] == pytest.approx(1389.9583)
    assert day["total_deals"] == 286 and day["interbank_deals"] == 99
    assert day["total_turnover_usd"] == pytest.approx(867851637.23)


def test_unreported_deals_are_missing_not_zero(feed):
    early = ns.nfem_rates(end="2025-12-31")
    assert early["total_deals"].isna().all()
    assert early["interbank_turnover_usd"].isna().all()
    # a reported day with zero NFEM turnover keeps its zero
    assert ns.nfem_rates(start="2026-12-09")["total_deals"].item() == 0


def test_date_bounds(feed):
    df = ns.nfem_rates(start="2025-01-01", end="2026-12-08")
    assert df["date"].dt.strftime("%Y-%m-%d").tolist() == ["2025-02-03", "2026-12-08"]


def test_bad_and_empty_response(fake_get):
    fake_get(cbn, [{"ratedate": "December-09-2026"}])
    with pytest.raises(NaijaDataError):
        ns.nfem_rates()
    fake_get(cbn, [])
    assert ns.nfem_rates().empty

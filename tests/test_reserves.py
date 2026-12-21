import importlib

import pandas as pd
import pytest

import naijastats as ns
from naijastats._http import NaijaDataError

cbn = importlib.import_module("naijastats.cbn")


def _rec(i, day, gross, liquid=None):
    liquid = gross * 0.99 if liquid is None else liquid
    return {
        "id": i,
        "moveDate": day,
        "gross": f"{gross * 1e9:.4f}",
        "liquid": f"{liquid * 1e9:.4f}",
        "blocked": f"{(gross - liquid) * 1e9:.4f}",
        "blockPercent": "1.0",
    }


RECORDS = [  # newest first, as the CBN feed sends them
    _rec(9, "02/02/2026", 46.5),
    _rec(8, "30/01/2026", 46.3),
    _rec(7, "29/01/2026", 46.2),
    _rec(6, "28/01/2026", 462.0, liquid=45.8),  # keying error: extra digit
    _rec(5, "27/01/2026", 46.1),
    _rec(4, "26/01/2026", 46.0),
    _rec(3, "23/01/2026", 45.9),
    _rec(2, "22/01/2026", 45.8),
    _rec(10, "22/01/2026", 45.85),  # duplicate date: later id wins
    _rec(1, "21/12/2025", 45.0),
]


@pytest.fixture
def feed(monkeypatch):
    calls = []

    def fake(url, params=None, timeout=30):
        calls.append((url, params))
        return RECORDS

    monkeypatch.setattr(cbn, "get_json", fake)
    return calls


def test_daily(feed):
    df = ns.reserves()
    assert feed[0] == (cbn.CBN_RESERVES_URL, {"format": "json"})
    assert list(df.columns) == ["date", "gross", "liquid", "blocked", "suspect"]
    assert df["date"].is_monotonic_increasing and df["date"].is_unique
    assert df.loc[df["date"] == "2026-01-22", "gross"].item() == pytest.approx(45.85)  # later id
    bad = df[df["suspect"]]
    assert bad["date"].tolist() == [pd.Timestamp("2026-01-28")]
    assert bad["gross"].item() == pytest.approx(462.0)  # kept as published
    assert df.loc[df["date"] == "2026-02-02", "gross"].item() == pytest.approx(46.5)  # billions


def test_filters_and_monthly(feed):
    jan = ns.reserves(start="2026-01-01", end="2026-01-31")
    assert jan["date"].min() == pd.Timestamp("2026-01-22") and len(jan) == 7
    m = ns.reserves(frequency="monthly")
    assert m["date"].tolist() == [
        pd.Timestamp(d) for d in ("2025-12-01", "2026-01-01", "2026-02-01")
    ]
    assert m.loc[m["date"] == "2026-01-01", "gross"].item() == pytest.approx(46.3)  # last good day
    assert not m["suspect"].any()
    with pytest.raises(ValueError):
        ns.reserves(frequency="weekly")


def test_bad_response(monkeypatch):
    monkeypatch.setattr(cbn, "get_json", lambda *a, **k: {"error": "x"})
    with pytest.raises(NaijaDataError):
        ns.reserves()
    monkeypatch.setattr(cbn, "get_json", lambda *a, **k: [{"id": 1, "moveDate": "01/01/2026"}])
    with pytest.raises(NaijaDataError, match="missing fields"):
        ns.reserves()

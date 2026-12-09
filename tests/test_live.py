"""Smoke tests against the real APIs. Run with: pytest -m live"""

import pandas as pd
import pytest

import naijastats as ns

pytestmark = pytest.mark.live


def test_cbn_live():
    df = ns.exchange_rates(currency="USD")
    assert not df.empty and (df["central"] > 0).all()


def test_worldbank_live():
    df = ns.indicator("population", start=2015, end=2020)
    assert len(df) >= 5 and (df["value"] > 1e8).all()


def test_nbs_inflation_live():
    df = ns.inflation(measure="headline")
    latest = df.iloc[-1]
    assert df["date"].min() <= pd.Timestamp("2023-01-01")
    assert 0 < latest["yoy_pct"] < 100 and latest["index"] > 100


def test_nbs_state_inflation_live():
    df = ns.state_inflation(measure="headline")
    assert df["state"].nunique() == 37
    assert set(df["state"]) <= set(ns.states()["state"])


def test_nbs_state_inflation_early_2025_tables_live():
    # Feb-Jun 2025 were published as standalone Excel "CPI Tables" files, not ZIPs
    df = ns.state_inflation(month="2025-02", measure="headline")
    assert df["state"].nunique() == 37 and df["yoy_pct"].notna().all()

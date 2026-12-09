"""Smoke tests against the real APIs. Run with: pytest -m live"""

import pytest

import naijastats as ns

pytestmark = pytest.mark.live


def test_cbn_live():
    df = ns.exchange_rates(currency="USD")
    assert not df.empty and (df["central"] > 0).all()


def test_worldbank_live():
    df = ns.indicator("population", start=2015, end=2020)
    assert len(df) >= 5 and (df["value"] > 1e8).all()

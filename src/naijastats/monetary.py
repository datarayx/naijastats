"""Central Bank of Nigeria (CBN): money supply, interest rates and interbank rates.

Sources: the public JSON feeds behind the CBN website's statistics pages.

* Money and Credit Statistics (https://www.cbn.gov.ng/rates/mnycredit.html):
  monthly from January 1993, annual 1960-1992, in millions of naira.
* Money Market Indicators (https://www.cbn.gov.ng/rates/mnymktind.html):
  monthly from January 2006, in percent: MPR, Treasury bill rate, deposit and lending rates.
* Inter-bank Rates (https://www.cbn.gov.ng/rates/interbankrates.html):
  daily from August 2001, in percent: call, open buy-back (OBB) and term rates.

naijastats never changes a published figure. Placeholders are returned as missing: CBN writes
0 for a rate on days or months with nothing to report. Interbank entries that cannot be read
as a single number are missing too, and implausible values are flagged in ``suspect``.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

import pandas as pd

from naijastats._dates import between
from naijastats._http import NaijaDataError, get_json
from naijastats._provenance import with_source

MONEY_URL = "https://www.cbn.gov.ng/api/GetAllMoneyAndCreditStats"
RATES_URL = "https://www.cbn.gov.ng/api/GetAllMoneyMarketIndicators"
INTERBANK_URL = "https://www.cbn.gov.ng/api/GetAllInterbankRates"

# CBN field -> naijastats series name
MONEY_SERIES = {
    "moneySupply_M3": "m3",
    "moneySupply_M2": "m2",
    "narrowMoney": "m1",
    "quasiMoney": "quasi_money",
    "currencyOutsideBanks": "currency_outside_banks",
    "demandDeposits": "demand_deposits",
    "cbnBills": "cbn_bills",
    "netForeignAssets": "net_foreign_assets",
    "netDomesticAssets": "net_domestic_assets",
    "netDomesticCredit": "net_domestic_credit",
    "creditToGovernment": "credit_to_government",
    "creditToGovernmentFed": "credit_to_federal_government",
    "mirrorAccounts": "mirror_accounts",
    "creditToPrivateSector": "credit_to_private_sector",
    "otherAssetsNet": "other_assets_net",
    "baseMoney": "base_money",
    "currencyInCirculation": "currency_in_circulation",
    "bankReserves": "bank_reserves",
    "specialInterventionReserves": "special_intervention_reserves",
}
RATE_SERIES = {
    "mpr": "mpr",
    "interBankCallRate": "interbank_call",
    "mrr": "mrr",
    "treasuryBill": "treasury_bill",
    "savingsDeposit": "savings_deposit",
    "oneMonthDeposit": "deposit_1m",
    "threeMonthsDeposit": "deposit_3m",
    "sixMonthsDeposit": "deposit_6m",
    "twelveMonthsDeposit": "deposit_12m",
    "primeLending": "prime_lending",
    "maxLending": "max_lending",
}
# Interbank rates above this (percent) are flagged: the highest genuine readings were about
# 200% during the 2016-2018 liquidity squeezes; entries such as "1050" (10.50) are keying errors.
INTERBANK_SUSPECT_ABOVE = 300.0

_NUM_RE = re.compile(r"\d+(?:\.\d+)?")


# --------------------------------------------------------------------------- series lists


def money_supply_series() -> pd.DataFrame:
    """The series available in :func:`money_supply`: one column, ``series``."""
    return pd.DataFrame({"series": list(MONEY_SERIES.values())})


def interest_rate_series() -> pd.DataFrame:
    """The series available in :func:`interest_rates`: one column, ``series``."""
    return pd.DataFrame({"series": list(RATE_SERIES.values())})


# --------------------------------------------------------------------------- helpers


def _records(url: str) -> pd.DataFrame:
    data = get_json(url, timeout=120)
    if not isinstance(data, list):
        raise NaijaDataError(f"Unexpected CBN response from {url}: expected a list of records")
    return pd.DataFrame.from_records(data)


def _require(df: pd.DataFrame, fields: Iterable[str], url: str) -> None:
    missing = set(fields) - set(df.columns)
    if missing:
        raise NaijaDataError(
            f"Unexpected CBN response from {url}: missing fields {sorted(missing)}"
        )


def _pick(series, names: dict[str, str], what: str) -> list[str] | None:
    if series is None:
        return None
    wanted = [series] if isinstance(series, str) else list(series)
    wanted = [str(s).strip().lower() for s in wanted]
    unknown = sorted(set(wanted) - set(names.values()))
    if unknown:
        raise ValueError(f"Unknown {what} {unknown}. Choose from: {', '.join(names.values())}")
    return wanted


def _finish(df: pd.DataFrame, keys: list[str], start, end, wide: bool, column: str) -> pd.DataFrame:
    df = between(df, start, end)
    df = df.sort_values(keys).reset_index(drop=True)
    if wide:
        return df.pivot(index="date", columns=column, values="value").sort_index()
    return df


def _monthly_long(raw: pd.DataFrame, names: dict[str, str], column: str) -> pd.DataFrame:
    month = pd.to_numeric(raw["tmonth"], errors="coerce")
    year = pd.to_numeric(raw["tyear"], errors="coerce")
    monthly = month.between(1, 12)
    frame = pd.DataFrame(
        {
            "date": pd.to_datetime(
                {"year": year.where(monthly, year), "month": month.where(monthly, 1), "day": 1},
                errors="coerce",
            ),
            "frequency": monthly.map({True: "monthly", False: "annual"}),
        }
    )
    for field, name in names.items():
        frame[name] = pd.to_numeric(raw[field].replace("", None), errors="coerce").to_numpy()
    frame = frame.dropna(subset=["date"]).drop_duplicates(["date", "frequency"], keep="last")
    return frame.melt(["date", "frequency"], var_name=column, value_name="value").dropna(
        subset=["value"]
    )


# --------------------------------------------------------------------------- money supply


@with_source("money_supply")
def money_supply(series=None, start=None, end=None, frequency: str = "monthly", wide: bool = False):
    """Money supply and credit aggregates from the CBN Money and Credit Statistics.

    Parameters
    ----------
    series : str or list of str, optional
        e.g. ``"m2"``, ``["m1", "m2", "m3"]``, ``"credit_to_private_sector"``. Default: all.
        See :func:`money_supply_series` for the full list.
    start, end : str, optional
        Inclusive date bounds, e.g. ``"2015-01"``.
    frequency : {"monthly", "annual"}
        ``"monthly"`` (from January 1993) or ``"annual"`` (1960-1992, as CBN publishes them).
    wide : bool, default False
        If True, one column per series with dates as the index.

    Returns
    -------
    pandas.DataFrame
        ``date, series, value`` in **millions of naira**. ``m1`` is narrow money; ``m3`` starts in
        December 2009. For annual figures ``date`` is 1 January of the year.
    """
    if frequency not in ("monthly", "annual"):
        raise ValueError("frequency must be 'monthly' or 'annual'")
    wanted = _pick(series, MONEY_SERIES, "series")
    raw = _records(MONEY_URL)
    if raw.empty:
        return pd.DataFrame(columns=["date", "series", "value"])
    _require(raw, ["tyear", "tmonth", *MONEY_SERIES], MONEY_URL)
    df = _monthly_long(raw, MONEY_SERIES, "series")
    df = df[df["frequency"] == frequency].drop(columns="frequency")
    if wanted is not None:
        df = df[df["series"].isin(wanted)]
    df = _finish(df, ["series", "date"], start, end, wide, "series")
    if frequency == "annual":
        df.attrs["frequency"] = "annual"  # read by to_usd() and deflate()
    return df


# --------------------------------------------------------------------------- interest rates


@with_source("interest_rates")
def interest_rates(series=None, start=None, end=None, wide: bool = False):
    """Monthly interest rates from the CBN Money Market Indicators, from January 2006.

    Parameters
    ----------
    series : str or list of str, optional
        ``"mpr"`` (Monetary Policy Rate), ``"interbank_call"``, ``"mrr"`` (Minimum Rediscount
        Rate, which the MPR replaced), ``"treasury_bill"``, ``"savings_deposit"``,
        ``"deposit_1m"``, ``"deposit_3m"``, ``"deposit_6m"``, ``"deposit_12m"``,
        ``"prime_lending"``, ``"max_lending"``. Default: all.
    start, end : str, optional
        Inclusive month bounds, e.g. ``"2020-01"``.
    wide : bool, default False
        If True, one column per series with dates as the index.

    Returns
    -------
    pandas.DataFrame
        ``date, series, value`` in percent per year. Months where CBN shows 0 (for example the
        MPR before it was introduced in December 2006) are left out as not reported.
    """
    wanted = _pick(series, RATE_SERIES, "series")
    raw = _records(RATES_URL)
    if raw.empty:
        return pd.DataFrame(columns=["date", "series", "value"])
    _require(raw, ["tyear", "tmonth", *RATE_SERIES], RATES_URL)
    df = _monthly_long(raw, RATE_SERIES, "series").drop(columns="frequency")
    df = df[df["value"] != 0]  # CBN placeholder for "not reported"
    if wanted is not None:
        df = df[df["series"].isin(wanted)]
    return _finish(df, ["series", "date"], start, end, wide, "series")


# --------------------------------------------------------------------------- interbank


def _clean_number(text) -> float:
    """One number from a CBN cell, or NaN. Never guesses between two different numbers."""
    s = re.sub(r"[\s%?|]", "", str(text))
    s = re.sub(r"\.{2,}", ".", s)
    s = re.sub(r"^(\d+),(\d+)$", r"\1.\2", s)  # decimal comma: "16,27"
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        return float(s)
    nums = {float(n) for n in _NUM_RE.findall(str(text).replace(",", "."))}
    # the same number typed twice ("17.45%\r\n17.45%") is still one number
    if len(nums) == 1 and not re.search(r"\d\.\s*$|\d\.\r?\n", str(text)):
        return nums.pop()
    return float("nan")


def _clean_range(text) -> tuple[float, float]:
    s = str(text).replace(",", ".")
    s = re.sub(r"\.{2,}", ".", s)
    nums = [float(n) for n in _NUM_RE.findall(s)]
    if len(nums) == 1:
        return nums[0], nums[0]
    if len(nums) == 2:
        return min(nums), max(nums)
    return float("nan"), float("nan")


def _rate_name(label) -> str:
    s = re.sub(r"\s+", " ", str(label)).strip().lower()
    s = re.sub(r" rate$", "", s)
    return s


@with_source("interbank_rates")
def interbank_rates(rate=None, start=None, end=None, wide: bool = False):
    """Daily interbank rates from CBN, from August 2001.

    Parameters
    ----------
    rate : str or list of str, optional
        ``"obb"`` (open buy-back), ``"call"``, or a term rate such as ``"7-day"``, ``"30-day"``,
        ``"90-day"``, ``"180-day"``, ``"360-day"``. Default: all.
    start, end : str, optional
        Inclusive date bounds, e.g. ``"2024-01-01"``.
    wide : bool, default False
        If True, one column per rate (weighted average) with dates as the index.

    Returns
    -------
    pandas.DataFrame
        ``date, rate, value, low, high, suspect``. ``value`` is CBN's weighted average (percent);
        ``low`` and ``high`` come from CBN's published range where it can be read. Days CBN
        marks NIL, "-" or 0 (no trades) are left out; entries holding two different numbers are
        missing rather than guessed. ``suspect`` flags values above 300%.
    """
    raw = _records(INTERBANK_URL)
    cols = ["date", "rate", "value", "low", "high", "suspect"]
    if raw.empty:
        return pd.DataFrame(columns=cols)
    _require(raw, ["ratedate", "ratetype", "range", "weightedaverage"], INTERBANK_URL)
    if "id" in raw.columns:
        raw = raw.assign(_id=pd.to_numeric(raw["id"], errors="coerce")).sort_values(
            "_id", kind="stable"
        )
    rng = raw["range"].map(_clean_range)
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(raw["ratedate"], format="%B-%d-%Y", errors="coerce"),
            "rate": raw["ratetype"].map(_rate_name),
            "value": raw["weightedaverage"].map(_clean_number),
            "low": [lo for lo, _ in rng],
            "high": [hi for _, hi in rng],
        }
    )
    df.loc[df["value"] == 0, "value"] = float("nan")  # 0 = no trades
    df.loc[(df["low"] == 0) & (df["high"] == 0), ["low", "high"]] = float("nan")
    df = df.dropna(subset=["date", "value"])
    df = df.drop_duplicates(["date", "rate"], keep="last")  # CBN's later entry
    df["suspect"] = df["value"] > INTERBANK_SUSPECT_ABOVE
    if rate is not None:
        wanted = [rate] if isinstance(rate, str) else list(rate)
        wanted = [_rate_name(r) for r in wanted]
        known = sorted({_rate_name(r) for r in raw["ratetype"].dropna()})
        unknown = sorted(set(wanted) - set(known))
        if unknown:
            raise ValueError(f"Unknown rate {unknown}. Choose from: {', '.join(known)}")
        df = df[df["rate"].isin(wanted)]
    return _finish(df[cols], ["rate", "date"], start, end, wide, "rate")

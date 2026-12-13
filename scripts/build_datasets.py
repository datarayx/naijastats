"""Build the bundled teaching datasets in src/naijastats/datasets/data/.

Needs internet access to the publishers (run it in GitHub Actions: datasets.yml).
Each dataset is a CSV plus a JSON file with its documentation. Values are taken from the
naijastats functions unchanged; only selection, reshaping and averaging are done here.

    python scripts/build_datasets.py            # build all
    python scripts/build_datasets.py states     # build one
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

import naijastats as ns

OUT = Path(__file__).resolve().parents[1] / "src" / "naijastats" / "datasets" / "data"
TODAY = datetime.now(tz=UTC).date().isoformat()

CITE = {
    "nbs": "National Bureau of Statistics (NBS), Nigeria",
    "cbn": "Central Bank of Nigeria (CBN), statistics database",
    "dhs": "The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. "
    "ICF. Originally funded by USAID. Available from api.dhsprogram.com",
    "unicef": "UNICEF Data Warehouse, United Nations Children's Fund, data.unicef.org "
    "(CC BY 3.0 IGO)",
    "wb": "World Bank, World Development Indicators (CC BY 4.0)",
}


def save(name: str, df: pd.DataFrame, meta: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = df.reset_index(drop=True)
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime("%Y-%m-%d")
    missing = [c for c in df.columns if c not in meta["columns"]]
    extra = [c for c in meta["columns"] if c not in df.columns]
    assert not missing and not extra, (name, missing, extra)
    df = df[list(meta["columns"])]  # save columns in the documented order
    df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    meta = {
        "name": name,
        **meta,
        "rows": len(df),
        "snapshot": TODAY,
        "naijastats_version": ns.__version__,
    }
    (OUT / f"{name}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    print(f"== {name}: {len(df)} rows x {df.shape[1]} columns")
    print(df.head(3).to_string())
    print(df.describe().round(2).to_string())


def _dated(df: pd.DataFrame) -> pd.DataFrame:
    """Index a frame by its date, whether the date is a column or already the index."""
    if "date" in df.columns:
        df = df.set_index("date")
    df.index = pd.to_datetime(df.index)
    return df.sort_index()


# --------------------------------------------------------------------------- datasets


def states() -> None:
    """Cross-section: one row per state, health, learning and prices."""
    base = ns.states()[["state", "capital", "zone"]].copy()
    base["region"] = base["zone"].str.startswith("North").map({True: "North", False: "South"})
    dhs = ns.dhs(
        ["stunting", "wasting", "skilled_birth_attendance", "basic_vaccination", "fertility_rate"],
        level="state",
        survey="NG2024DHS",
    )
    wide = dhs.pivot_table(index="area", columns="indicator", values="value")
    wide = wide.rename(
        columns={"skilled_birth_attendance": "skilled_births", "basic_vaccination": "vaccination"}
    )
    u5 = ns.unicef("under5_mortality", level="state", start=2021, end=2021)
    nn = ns.unicef("neonatal_mortality", level="state", start=2021, end=2021)
    rd = ns.unicef("foundational_reading", level="state")
    nm = ns.unicef("foundational_numeracy", level="state")
    infl = ns.state_inflation()
    month = infl["date"].max()
    last = infl[infl["date"] == month].pivot_table(
        index="state", columns="measure", values="yoy_pct"
    )
    df = (
        base.set_index("state")
        .join(wide[["stunting", "wasting", "skilled_births", "vaccination", "fertility_rate"]])
        .join(u5.set_index("area")["value"].rename("under5_mortality"))
        .join(nn.set_index("area")["value"].rename("neonatal_mortality"))
        .join(rd.set_index("area")["value"].rename("reading"))
        .join(nm.set_index("area")["value"].rename("numeracy"))
        .join(last["headline"].rename("inflation"))
        .join(last["food"].rename("food_inflation"))
        .reset_index()
    )
    save(
        "states",
        df,
        {
            "title": "Nigeria's 36 states and the FCT: health, learning and prices",
            "description": "One row per state. Child health and fertility from the 2024 DHS, "
            "child mortality (UN IGME estimates, 2021), foundational learning (MICS 2021) and "
            f"inflation in {month:%B %Y} (NBS). Use it for correlation, regression, ranking and "
            "comparisons between zones.",
            "unit_of_observation": "state (36 states and the Federal Capital Territory)",
            "columns": {
                "state": "State name, as in ns.states()",
                "capital": "State capital",
                "zone": "Geopolitical zone",
                "region": "North or South (the three northern zones vs the three southern zones)",
                "stunting": "% of children under 5 too short for their age (DHS 2024)",
                "wasting": "% of children under 5 too thin for their height (DHS 2024)",
                "skilled_births": "% of births attended by a skilled provider (DHS 2024)",
                "vaccination": "% of children 12-23 months with all basic vaccinations (DHS 2024)",
                "fertility_rate": "Total fertility rate, children per woman (DHS 2024)",
                "under5_mortality": "Deaths before age 5 per 1,000 live births (UN IGME estimate, "
                "2021)",
                "neonatal_mortality": "Deaths in the first 28 days per 1,000 live births (UN IGME "
                "estimate, 2021)",
                "reading": "% of children aged 7-14 with foundational reading skills (MICS 2021)",
                "numeracy": "% of children aged 7-14 with foundational numeracy skills (MICS 2021)",
                "inflation": f"Headline inflation, % year on year, {month:%B %Y} (NBS)",
                "food_inflation": f"Food inflation, % year on year, {month:%B %Y} (NBS)",
            },
            "sources": [CITE["dhs"], CITE["unicef"], CITE["nbs"]],
            "notes": [
                "Measures come from different years (2021-2024, and the latest month for prices).",
                (
                    "State survey estimates have wide confidence intervals; see ns.dhs() and "
                    "ns.unicef() for ci_low and ci_high."
                ),
                (
                    "The 2024 DHS is used rather than the 2025 DHS because the 2025 nutrition figures "
                    "for Imo (0-0.8%) look wrong."
                ),
                (
                    "Correlations across states are ecological: they need not hold for individual "
                    "children."
                ),
            ],
            "exercises": [
                (
                    "Regress reading on stunting. Then add region. How much of the relationship "
                    "is a North-South difference?"
                ),
                (
                    "Which states do better on reading than their stunting rate predicts? Look at "
                    "the residuals."
                ),
                "Compare the median of each measure by zone. Which zone is most unequal inside?",
                "Is food inflation related to the health measures? Why might it be, or not?",
                (
                    "Build a summary index from the health and learning columns. How sensitive is the "
                    "ranking to the weights?"
                ),
            ],
        },
    )


def child_mortality_panel() -> None:
    """Panel: state x year under-5 and neonatal mortality, 2000-2021."""
    u5 = ns.unicef("under5_mortality", level="state")
    nn = ns.unicef("neonatal_mortality", level="state")
    keys = ["area", "year"]
    df = (
        u5[keys + ["value", "ci_low", "ci_high"]]
        .rename(
            columns={"value": "under5_mortality", "ci_low": "under5_low", "ci_high": "under5_high"}
        )
        .merge(
            nn[keys + ["value", "ci_low", "ci_high"]].rename(
                columns={
                    "value": "neonatal_mortality",
                    "ci_low": "neonatal_low",
                    "ci_high": "neonatal_high",
                }
            ),
            on=keys,
            how="outer",
        )
        .rename(columns={"area": "state"})
        .merge(ns.states()[["state", "zone"]], on="state")
    )
    df = df[
        ["state", "zone", "year"] + [c for c in df.columns if c not in ("state", "zone", "year")]
    ]
    df = df.sort_values(["state", "year"])
    save(
        "child_mortality_panel",
        df,
        {
            "title": "Child mortality by state, 2000-2021 (panel)",
            "description": "UN Inter-agency Group for Child Mortality Estimation (UN IGME) "
            "estimates of under-5 and neonatal mortality for every state and year, with 90% "
            "uncertainty bounds. A balanced panel for teaching growth rates, convergence and "
            "panel models.",
            "unit_of_observation": "state-year",
            "columns": {
                "state": "State name",
                "zone": "Geopolitical zone",
                "year": "Year",
                "under5_mortality": "Deaths before age 5 per 1,000 live births",
                "under5_low": "Lower 90% uncertainty bound",
                "under5_high": "Upper 90% uncertainty bound",
                "neonatal_mortality": "Deaths in the first 28 days per 1,000 live births",
                "neonatal_low": "Lower 90% uncertainty bound",
                "neonatal_high": "Upper 90% uncertainty bound",
            },
            "sources": [CITE["unicef"]],
            "notes": [
                "These are model estimates that smooth several surveys, not direct survey figures.",
                "Years are smooth by construction, so year-to-year changes understate noise.",
            ],
            "exercises": [
                (
                    "Compute each state's average annual rate of reduction (ARR) in under-5 "
                    "mortality between 2000 and 2021. Which states improved fastest?"
                ),
                (
                    "Test for beta-convergence: regress the ARR on the 2000 level. Are states with "
                    "higher mortality catching up?"
                ),
                "Has the gap between the North and the South narrowed? Plot the zone medians.",
                "What share of under-5 deaths happen in the first month, and is it rising?",
                "Fit a fixed-effects model of log mortality on a time trend with state effects.",
            ],
        },
    )


def macro_monthly() -> None:
    """Monthly CBN series from 2009: exchange rate, interest rates, money, oil."""
    start = "2009-01-01"
    fx = ns.exchange_rates("USD", start=start)
    fx = fx[~fx["suspect"]]
    fx = _dated(fx)["central"].resample("MS").mean().rename("usd_rate")
    rates = ns.interest_rates(["mpr", "treasury_bill", "prime_lending"], start=start, wide=True)
    rates = _dated(rates).resample("MS").last()
    money = ns.money_supply(["m2", "credit_to_private_sector"], start=start, wide=True)
    money = _dated(money).resample("MS").last() / 1000  # billions of naira
    money = money.rename(columns={"m2": "m2_bn", "credit_to_private_sector": "private_credit_bn"})
    oil = _dated(ns.crude_oil(start=start)).resample("MS").mean(numeric_only=True)
    oil = oil.rename(
        columns={"price": "oil_price", "production": "oil_production", "exports": "oil_exports"}
    )
    df = pd.concat(
        [
            fx,
            rates[["mpr", "treasury_bill", "prime_lending"]],
            money,
            oil[["oil_price", "oil_production", "oil_exports"]],
        ],
        axis=1,
    )
    df = df[df.index >= start].dropna(how="all").reset_index().rename(columns={"index": "date"})
    save(
        "macro_monthly",
        df,
        {
            "title": "Nigeria's monetary and oil economy, monthly since 2009",
            "description": "The official naira-dollar rate, policy and market interest rates, "
            "money supply, private credit and crude oil, from the Central Bank of Nigeria. For "
            "time-series teaching: trends, growth rates, lags, structural breaks and simple VARs.",
            "unit_of_observation": "month (first day of the month)",
            "columns": {
                "date": "Month",
                "usd_rate": "Official exchange rate, naira per US dollar, monthly average of daily "
                "central rates (CBN; days flagged as likely keying errors excluded)",
                "mpr": "Monetary Policy Rate, % per year, end of month",
                "treasury_bill": "91-day Treasury bill rate, % per year",
                "prime_lending": "Prime lending rate, % per year",
                "m2_bn": "Broad money (M2), billions of naira",
                "private_credit_bn": "Credit to the private sector, billions of naira",
                "oil_price": "Bonny Light crude, US$ per barrel, monthly average",
                "oil_production": "Nigeria's crude oil production, million barrels per day",
                "oil_exports": "Nigeria's crude oil exports, million barrels per day",
            },
            "sources": [CITE["cbn"]],
            "notes": [
                (
                    "In June 2023 the official and market exchange rates were unified: the official "
                    "rate jumped from about 460 to over 750 naira per dollar. Treat it as a "
                    "structural break."
                ),
                "Series end at different months depending on CBN's release calendar.",
            ],
            "exercises": [
                "Plot usd_rate on a log scale. Date the major devaluations.",
                (
                    "Compute annual M2 growth and compare it with the MPR. Did tightening slow money "
                    "growth?"
                ),
                (
                    "Regress monthly changes in the log exchange rate on changes in the log oil price, "
                    "before and after June 2023."
                ),
                "Test usd_rate for a unit root (ADF) and for a break in June 2023.",
                "How did oil production move during 2016 and 2021? What explains the falls?",
            ],
        },
    )


def inflation_monthly() -> None:
    """Monthly NBS inflation, 2024 base, from 2023."""
    inf = ns.inflation()
    yoy = inf.pivot_table(index="date", columns="measure", values="yoy_pct").add_suffix("_yoy")
    mom = inf.pivot_table(index="date", columns="measure", values="mom_pct").add_suffix("_mom")
    df = yoy.join(mom).reset_index()
    order = ["date"] + [
        f"{m}_{k}" for k in ("yoy", "mom") for m in ("headline", "food", "core", "all_less_farm")
    ]
    df = df[[c for c in order if c in df.columns]]
    cols = {"date": "Month"}
    names = {
        "headline": "Headline (all items)",
        "food": "Food",
        "core": "Core (all items less farm produce and energy)",
        "all_less_farm": "All items less farm produce",
    }
    for m, label in names.items():
        cols[f"{m}_yoy"] = f"{label} inflation, % change from the same month a year earlier"
        cols[f"{m}_mom"] = f"{label} inflation, % change from the previous month"
    cols = {k: v for k, v in cols.items() if k in df.columns}
    save(
        "inflation_monthly",
        df,
        {
            "title": "Inflation in Nigeria, monthly (NBS, 2024 base)",
            "description": "Headline, food and core consumer price inflation from the National "
            "Bureau of Statistics' rebased CPI (2024 = 100). NBS back-cast the index to January "
            "2023, so inflation rates start in January 2024.",
            "unit_of_observation": "month",
            "columns": cols,
            "sources": [CITE["nbs"]],
            "notes": [
                (
                    "NBS rebased the CPI in January 2025; earlier figures on the old (2009) base are "
                    "not comparable and are not included."
                ),
            ],
            "exercises": [
                (
                    "Annualise the month-on-month rates and compare them with the year-on-year rates. "
                    "Which reacts faster to a price shock?"
                ),
                "When did food inflation fall below headline inflation, and why might it?",
                (
                    "Join with macro_monthly and look at the exchange rate's lagged effect on "
                    "inflation."
                ),
            ],
        },
    )


def food_prices() -> None:
    """Monthly national average prices of common staples (NBS Selected Food Price Watch)."""
    # NBS changed the basket (items, quantities, names) in January 2025; use the new basket only,
    # so each column measures the same product throughout.
    raw = ns.food_prices(start="2025-01")
    items = set(raw["item"])
    print("All items:", sorted(items))
    wanted = {
        "rice": ["Rice Local, short-Grained"],
        "beans": ["Beans Brown"],
        "garri": ["Garri white"],
        "yam": ["Yam Tuber"],
        "maize": ["Maize (Corn) Grains (White) sold loose"],
        "tomato": ["Tomatoes, fresh"],
        "onion": ["Onions, fresh"],
        "palm_oil": ["Palm oil, 75cl"],
        "vegetable_oil": ["Vegetable Oil, 75cl"],
        "bread": ["Bread (sliced), 450g"],
        "eggs": ["Agric hen eggs, (a Crate of 30 pieces)", "Agric hen eggs"],
        "beef": ["Beef Boneless"],
        "chicken": ["Chicken meat (Frozen)"],
    }
    chosen = {}
    for key, names in wanted.items():
        present = [n for n in names if n in items]
        if present:  # the name with the most months
            counts = raw[raw["item"].isin(present)].groupby("item")["date"].nunique()
            chosen[counts.idxmax()] = key
    print("Chosen:", chosen)
    sel = raw[raw["item"].isin(chosen)]
    df = sel.pivot_table(index="date", columns="item", values="price").rename(columns=chosen)
    df = df[[k for k in wanted if k in df.columns]].reset_index()
    cols = {"date": "Month"}
    for item, key in chosen.items():
        cols[key] = f"Average price, naira: {item}"
    save(
        "food_prices",
        df,
        {
            "title": "Prices of common foods in Nigeria, monthly (NBS)",
            "description": "National average retail prices of staple foods from the NBS Selected "
            "Food Price Watch, in naira for the quantity NBS states in each column's description.",
            "unit_of_observation": "month",
            "columns": cols,
            "sources": [CITE["nbs"]],
            "notes": [
                "Prices are nominal. Deflate with inflation_monthly to compare real prices.",
                "Months NBS did not publish are missing.",
            ],
            "exercises": [
                "Which food's price rose most over the period? Compute total and annualised growth.",
                "Build a simple food basket and compare its inflation with NBS food inflation.",
                "Which prices move together? Compute correlations of monthly % changes.",
                "Is there seasonality in tomato or onion prices? Plot by calendar month.",
            ],
        },
    )


def peers_annual() -> None:
    """Annual World Bank indicators for Nigeria and four peers."""
    countries = {
        "NGA": "Nigeria",
        "GHA": "Ghana",
        "KEN": "Kenya",
        "ZAF": "South Africa",
        "EGY": "Egypt",
    }
    names = [
        "gdp_growth",
        "inflation",
        "gdp_per_capita",
        "population",
        "life_expectancy",
        "under5_mortality",
    ]
    frames = []
    for code, country in countries.items():
        parts = []
        for n in names:
            d = ns.indicator(n, start=1990, country=code)
            parts.append(d.set_index("year")["value"].rename(n))
        f = pd.concat(parts, axis=1).reset_index()
        f.insert(0, "country", country)
        frames.append(f)
    df = pd.concat(frames).rename(columns={"index": "year"})
    df = df[["country", "year"] + names].sort_values(["country", "year"])
    save(
        "peers_annual",
        df,
        {
            "title": "Nigeria and four peers, annual since 1990 (World Bank)",
            "description": "Growth, inflation, income per person, population, life expectancy and "
            "child mortality for Nigeria, Ghana, Kenya, South Africa and Egypt, from the World "
            "Development Indicators.",
            "unit_of_observation": "country-year",
            "columns": {
                "country": "Country",
                "year": "Year",
                "gdp_growth": "Real GDP growth, % per year",
                "inflation": "Consumer price inflation, % per year",
                "gdp_per_capita": "GDP per person, current US$",
                "population": "Total population",
                "life_expectancy": "Life expectancy at birth, years",
                "under5_mortality": "Deaths before age 5 per 1,000 live births",
            },
            "sources": [CITE["wb"]],
            "notes": [
                (
                    "GDP per person in current US$ moves with exchange rates; use growth rates or "
                    "PPP data for comparisons of living standards."
                ),
            ],
            "exercises": [
                (
                    "Compute growth in GDP per person (GDP growth minus population growth). How does "
                    "Nigeria compare since 2015?"
                ),
                "Plot inflation for all five countries. Which had the most stable prices?",
                (
                    "Regress under-5 mortality on log GDP per person across country-years. Is "
                    "Nigeria above or below the line?"
                ),
            ],
        },
    )


BUILDERS = {
    "states": states,
    "child_mortality_panel": child_mortality_panel,
    "macro_monthly": macro_monthly,
    "inflation_monthly": inflation_monthly,
    "food_prices": food_prices,
    "peers_annual": peers_annual,
}

if __name__ == "__main__":
    targets = sys.argv[1:] or list(BUILDERS)
    failed = []
    for name in targets:
        try:
            BUILDERS[name]()
        except Exception as exc:  # noqa: BLE001 - report and continue with the rest
            failed.append(name)
            print(f"!! {name} failed: {type(exc).__name__}: {exc}")
    if failed:
        print("::warning::Failed:", ", ".join(failed))

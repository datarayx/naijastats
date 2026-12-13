# Teaching datasets

Six small, cleaned datasets ship **inside** naijastats. They work offline and give the same
numbers every time, so a whole class, or every reader of an exercise, sees identical data.
Each comes with column definitions, sources to cite, caveats and exercises.

```python
import naijastats as ns

ns.datasets.list_datasets()                  # what's available
df = ns.datasets.load("states")             # a DataFrame, no internet needed
print(ns.datasets.describe("states"))       # definitions, sources, exercises
```

The datasets are fixed snapshots taken from the official sources with the live functions
(e.g. `ns.dhs()`, `ns.exchange_rates()`), which you should use for the latest figures. Values
are as the publishers released them; the snapshots only select, reshape and average.

| Dataset | What it is | Rows | Unit |
|---|---|---|---|
| [`child_mortality_panel`](#child_mortality_panel) | Child mortality by state, 2000-2021 (panel) | 814 | state-year |
| [`food_prices`](#food_prices) | Prices of common foods in Nigeria, monthly (NBS) | 17 | month |
| [`inflation_monthly`](#inflation_monthly) | Inflation in Nigeria, monthly (NBS, 2024 base) | 34 | month |
| [`macro_monthly`](#macro_monthly) | Nigeria's monetary and oil economy, monthly since 2009 | 216 | month (first day of the month) |
| [`peers_annual`](#peers_annual) | Nigeria and four peers, annual since 1990 (World Bank) | 180 | country-year |
| [`states`](#states) | Nigeria's 36 states and the FCT: health, learning and prices | 37 | state (36 states and the Federal Capital Territory) |

## `child_mortality_panel`

**Child mortality by state, 2000-2021 (panel).** UN Inter-agency Group for Child Mortality Estimation (UN IGME) estimates of under-5 and neonatal mortality for every state and year, with 90% uncertainty bounds. A balanced panel for teaching growth rates, convergence and panel models.

*814 rows, one per state-year. Snapshot taken 2026-12-13.*

| Column | Definition |
|---|---|
| `state` | State name |
| `zone` | Geopolitical zone |
| `year` | Year |
| `under5_mortality` | Deaths before age 5 per 1,000 live births |
| `under5_low` | Lower 90% uncertainty bound |
| `under5_high` | Upper 90% uncertainty bound |
| `neonatal_mortality` | Deaths in the first 28 days per 1,000 live births |
| `neonatal_low` | Lower 90% uncertainty bound |
| `neonatal_high` | Upper 90% uncertainty bound |

**Things to know**

- These are model estimates that smooth several surveys, not direct survey figures.
- Years are smooth by construction, so year-to-year changes understate noise.

**Exercises**

1. Compute each state's average annual rate of reduction (ARR) in under-5 mortality between 2000 and 2021. Which states improved fastest?
2. Test for beta-convergence: regress the ARR on the 2000 level. Are states with higher mortality catching up?
3. Has the gap between the North and the South narrowed? Plot the zone medians.
4. What share of under-5 deaths happen in the first month, and is it rising?
5. Fit a fixed-effects model of log mortality on a time trend with state effects.

**Cite:** UNICEF Data Warehouse, United Nations Children's Fund, data.unicef.org (CC BY 3.0 IGO). Data via naijastats.

## `food_prices`

**Prices of common foods in Nigeria, monthly (NBS).** National average retail prices of staple foods from the NBS Selected Food Price Watch, in naira for the quantity NBS states in each column's description.

*17 rows, one per month. Snapshot taken 2026-12-13.*

| Column | Definition |
|---|---|
| `date` | Month |
| `rice` | Average price, naira: Rice Local, short-Grained |
| `beans` | Average price, naira: Beans Brown |
| `garri` | Average price, naira: Garri white |
| `yam` | Average price, naira: Yam Tuber |
| `maize` | Average price, naira: Maize (Corn) Grains (White) sold loose |
| `tomato` | Average price, naira: Tomatoes, fresh |
| `onion` | Average price, naira: Onions, fresh |
| `palm_oil` | Average price, naira: Palm oil, 75cl |
| `vegetable_oil` | Average price, naira: Vegetable Oil, 75cl |
| `bread` | Average price, naira: Bread (sliced), 450g |
| `eggs` | Average price, naira: Agric hen eggs |
| `beef` | Average price, naira: Beef Boneless |
| `chicken` | Average price, naira: Chicken meat (Frozen) |

**Things to know**

- Prices are nominal. Deflate with inflation_monthly to compare real prices.
- Months NBS did not publish are missing.

**Exercises**

1. Which food's price rose most over the period? Compute total and annualised growth.
2. Build a simple food basket and compare its inflation with NBS food inflation.
3. Which prices move together? Compute correlations of monthly % changes.
4. Is there seasonality in tomato or onion prices? Plot by calendar month.

**Cite:** National Bureau of Statistics (NBS), Nigeria. Data via naijastats.

## `inflation_monthly`

**Inflation in Nigeria, monthly (NBS, 2024 base).** Headline, food and core consumer price inflation from the National Bureau of Statistics' rebased CPI (2024 = 100). NBS back-cast the index to January 2023, so inflation rates start in January 2024.

*34 rows, one per month. Snapshot taken 2026-12-13.*

| Column | Definition |
|---|---|
| `date` | Month |
| `headline_yoy` | Headline (all items) inflation, % change from the same month a year earlier |
| `headline_mom` | Headline (all items) inflation, % change from the previous month |
| `food_yoy` | Food inflation, % change from the same month a year earlier |
| `food_mom` | Food inflation, % change from the previous month |
| `core_yoy` | Core (all items less farm produce and energy) inflation, % change from the same month a year earlier |
| `core_mom` | Core (all items less farm produce and energy) inflation, % change from the previous month |
| `all_less_farm_yoy` | All items less farm produce inflation, % change from the same month a year earlier |
| `all_less_farm_mom` | All items less farm produce inflation, % change from the previous month |

**Things to know**

- NBS rebased the CPI in January 2025; earlier figures on the old (2009) base are not comparable and are not included.

**Exercises**

1. Annualise the month-on-month rates and compare them with the year-on-year rates. Which reacts faster to a price shock?
2. When did food inflation fall below headline inflation, and why might it?
3. Join with macro_monthly and look at the exchange rate's lagged effect on inflation.

**Cite:** National Bureau of Statistics (NBS), Nigeria. Data via naijastats.

## `macro_monthly`

**Nigeria's monetary and oil economy, monthly since 2009.** The official naira-dollar rate, policy and market interest rates, money supply, private credit and crude oil, from the Central Bank of Nigeria. For time-series teaching: trends, growth rates, lags, structural breaks and simple VARs.

*216 rows, one per month (first day of the month). Snapshot taken 2026-12-13.*

| Column | Definition |
|---|---|
| `date` | Month |
| `usd_rate` | Official exchange rate, naira per US dollar, monthly average of daily central rates (CBN; days flagged as likely keying errors excluded) |
| `mpr` | Monetary Policy Rate, % per year, end of month |
| `treasury_bill` | 91-day Treasury bill rate, % per year |
| `prime_lending` | Prime lending rate, % per year |
| `m2_bn` | Broad money (M2), billions of naira |
| `private_credit_bn` | Credit to the private sector, billions of naira |
| `oil_price` | Bonny Light crude, US$ per barrel, monthly average |
| `oil_production` | Nigeria's crude oil production, million barrels per day |
| `oil_exports` | Nigeria's crude oil exports, million barrels per day |

**Things to know**

- In June 2023 the official and market exchange rates were unified: the official rate jumped from about 460 to over 750 naira per dollar. Treat it as a structural break.
- Series end at different months depending on CBN's release calendar.

**Exercises**

1. Plot usd_rate on a log scale. Date the major devaluations.
2. Compute annual M2 growth and compare it with the MPR. Did tightening slow money growth?
3. Regress monthly changes in the log exchange rate on changes in the log oil price, before and after June 2023.
4. Test usd_rate for a unit root (ADF) and for a break in June 2023.
5. How did oil production move during 2016 and 2021? What explains the falls?

**Cite:** Central Bank of Nigeria (CBN), statistics database. Data via naijastats.

## `peers_annual`

**Nigeria and four peers, annual since 1990 (World Bank).** Growth, inflation, income per person, population, life expectancy and child mortality for Nigeria, Ghana, Kenya, South Africa and Egypt, from the World Development Indicators.

*180 rows, one per country-year. Snapshot taken 2026-12-13.*

| Column | Definition |
|---|---|
| `country` | Country |
| `year` | Year |
| `gdp_growth` | Real GDP growth, % per year |
| `inflation` | Consumer price inflation, % per year |
| `gdp_per_capita` | GDP per person, current US$ |
| `population` | Total population |
| `life_expectancy` | Life expectancy at birth, years |
| `under5_mortality` | Deaths before age 5 per 1,000 live births |

**Things to know**

- GDP per person in current US$ moves with exchange rates; use growth rates or PPP data for comparisons of living standards.

**Exercises**

1. Compute growth in GDP per person (GDP growth minus population growth). How does Nigeria compare since 2015?
2. Plot inflation for all five countries. Which had the most stable prices?
3. Regress under-5 mortality on log GDP per person across country-years. Is Nigeria above or below the line?

**Cite:** World Bank, World Development Indicators (CC BY 4.0). Data via naijastats.

## `states`

**Nigeria's 36 states and the FCT: health, learning and prices.** One row per state. Child health and fertility from the 2024 DHS, child mortality (UN IGME estimates, 2021), foundational learning (MICS 2021) and inflation in October 2026 (NBS). Use it for correlation, regression, ranking and comparisons between zones.

*37 rows, one per state (36 states and the Federal Capital Territory). Snapshot taken 2026-12-13.*

| Column | Definition |
|---|---|
| `state` | State name, as in ns.states() |
| `capital` | State capital |
| `zone` | Geopolitical zone |
| `region` | North or South (the three northern zones vs the three southern zones) |
| `stunting` | % of children under 5 too short for their age (DHS 2024) |
| `wasting` | % of children under 5 too thin for their height (DHS 2024) |
| `skilled_births` | % of births attended by a skilled provider (DHS 2024) |
| `vaccination` | % of children 12-23 months with all basic vaccinations (DHS 2024) |
| `fertility_rate` | Total fertility rate, children per woman (DHS 2024) |
| `under5_mortality` | Deaths before age 5 per 1,000 live births (UN IGME estimate, 2021) |
| `neonatal_mortality` | Deaths in the first 28 days per 1,000 live births (UN IGME estimate, 2021) |
| `reading` | % of children aged 7-14 with foundational reading skills (MICS 2021) |
| `numeracy` | % of children aged 7-14 with foundational numeracy skills (MICS 2021) |
| `inflation` | Headline inflation, % year on year, October 2026 (NBS) |
| `food_inflation` | Food inflation, % year on year, October 2026 (NBS) |

**Things to know**

- Measures come from different years (2021-2024, and the latest month for prices).
- State survey estimates have wide confidence intervals; see ns.dhs() and ns.unicef() for ci_low and ci_high.
- The 2024 DHS is used rather than the 2025 DHS because the 2025 nutrition figures for Imo (0-0.8%) look wrong.
- Correlations across states are ecological: they need not hold for individual children.

**Exercises**

1. Regress reading on stunting. Then add region. How much of the relationship is a North-South difference?
2. Which states do better on reading than their stunting rate predicts? Look at the residuals.
3. Compare the median of each measure by zone. Which zone is most unequal inside?
4. Is food inflation related to the health measures? Why might it be, or not?
5. Build a summary index from the health and learning columns. How sensitive is the ranking to the weights?

**Cite:** The DHS Program Indicator Data API, The Demographic and Health Surveys (DHS) Program. ICF. Originally funded by USAID. Available from api.dhsprogram.com; UNICEF Data Warehouse, United Nations Children's Fund, data.unicef.org (CC BY 3.0 IGO); National Bureau of Statistics (NBS), Nigeria. Data via naijastats.

## Licence

The datasets are redistributed with attribution under each publisher's terms: UNICEF
(CC BY 3.0 IGO) and the World Bank (CC BY 4.0) license their data openly; NBS, CBN and The
DHS Program publish theirs as public information to be cited. Cite the original sources
listed for each dataset, and naijastats if it helped ([how to cite](cite.md)).

**For maintainers:** the snapshots are rebuilt by the *Build teaching datasets* workflow
(`scripts/build_datasets.py`), which pushes them to a review branch before they are copied
into `src/naijastats/datasets/data/`.
